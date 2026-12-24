**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

Both ends are Blood's own `H2Conn`. The client sends its request before it has read the server's SETTINGS, which HTTP/2 allows.

`package.blood`
```blood
Package {
    name: "h2win"
    src: "."
    entry: "h2win.main"
    ffi: Ffi {}
    caps: [.Stdio, .Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    deps: [
        Dep { name: "http", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
}
```
`main.blood`
```blood
namespace h2win

fn go() needs { std.sys.Stdio } fails { http.H2Error, http.BadUrl } {
    let cw = std.bytes.Bytes.new()
    let sw = std.bytes.Bytes.new()
    let client = http.H2Conn.open(.Client, http.H2Config {}, mut cw)
    let server = http.H2Conn.open(.Server, http.H2Config { initial_stream_window: 8_192 }, mut sw)
    let m = http.H2Message.request(.Post, http.Url { scheme: .Http, host: "a", port: 80, target: "/" })?
    m.body.push_str(std.text.repeat("x", 10_000))
    let _ = client.request(move m, mut cw)?
    let at: u64 = 0
    match server.receive(cw.view_of(), mut at, mut sw)? {
        .Some(.Message { message, .. }) => { std.sys.Stdio.eprintln("server got ${message.body.len()} bytes") },
        _ => { std.sys.Stdio.eprintln("no message") },
    }
}

pub fn main() needs { std.sys.Stdio } {
    try { go()? } catch {
        http.H2Error { stream, code } => { std.sys.Stdio.eprintln("H2Error stream=${stream} code=${code.to_u32()}") },
        http.BadUrl { .. } => { std.sys.Stdio.eprintln("url") },
    }
}
```

**Expected vs actual**
- Expected: `server got 10000 bytes`
- Actual: `H2Error stream=1 code=3`, which is `FLOW_CONTROL_ERROR`

It depends on timing: if the client reads SETTINGS first, the same request works. python-h2 as the client hits it too. Only servers with `initial_stream_window` below 65,535 are affected. The default and larger windows are fine.

RFC 9113 section 6.9.2: "Prior to receiving a SETTINGS frame that sets a value for SETTINGS_INITIAL_WINDOW_SIZE, an endpoint can only use the default initial window size". Section 6.9.3 says the receiver "MUST be prepared to receive data that exceeds this window size, since the sender might send data that exceeds the lower limit prior to processing the SETTINGS frame."

**Cause**

`pkg/http/h2/recv.blood` and `send.blood` give every new stream the configured window at once, without looking at `settings_ack`, which `h2.blood` already tracks.

With the patch, streams opened before the SETTINGS ACK start with 65,535 bytes. On the ACK they shrink by the difference. The window can go below zero then, as the RFC allows, so it becomes an `i64`. After the ACK the smaller limit is enforced as before.

**Tested**

- `h2_stream_tests.blood`: 33 of 33. The new test fails without the source change. Three existing assertions there needed `.to_i64()`.
- `blood test pkg/http` at 13e6d06a: 1,201 passed, 0 failed. Another 80 didn't run, because this machine lacks the ngtcp2 headers. `pkg/grpc`: 190 of 190.
- 450 random conversations with python-h2 sending first: 8 failed before, 0 after.

**Patch**

```diff
--- a/pkg/http/h2/h2.blood
+++ b/pkg/http/h2/h2.blood
@@ -118,7 +118,8 @@
     /// receive_stream with incremental events and explicit receive-window release.
     pub mode: H2Mode = .Buffered,
     /// Advertised stream receive window (SETTINGS_INITIAL_WINDOW_SIZE). A non-default value
-    /// is sent in the opening SETTINGS frame; each new stream starts with this credit.
+    /// is sent in the opening SETTINGS frame; each new stream starts with this credit. Below
+    /// 65,535 it binds once the peer acknowledges SETTINGS; until then the default applies.
     pub initial_stream_window: u32 = 65_535,
     /// Connection receive window. Above 65,535 an opening stream-0 WINDOW_UPDATE carries the
     /// difference. Ordinary default 65,535 keeps the old wire bytes.
@@ -234,7 +235,9 @@
 priv struct H2Stream {
     priv id: u32,
     priv send_window: i64,
-    priv recv_window: u32 = H2_WINDOW,
+    /// Receive credit as the peer sees it. Signed: a peer may spend the default 65,535 bytes
+    /// before our smaller SETTINGS_INITIAL_WINDOW_SIZE reaches it ([[h2_recv_settled]]).
+    priv recv_window: i64 = 65_535,
     /// Streaming: delivered payload bytes not yet released back to the peer.
     priv recv_held: u64 = 0,
     /// Streaming: cumulative received payload bytes for Content-Length validation.
@@ -463,6 +466,28 @@
     if capped > H2_WINDOW { capped } else { H2_WINDOW }
 }
 
+/// Credit a new stream starts with. Until the peer acknowledges our SETTINGS it may still be
+/// sending under the default window, which has to be honored (RFC 9113 §6.9.3).
+@inline(always)
+priv fn h2_stream_credit(c: H2Conn) -> i64 {
+    let limit: u32 = h2_stream_limit(c.cfg)
+    if !c.settings_ack && limit < H2_WINDOW { H2_WINDOW.to_i64() } else { limit.to_i64() }
+}
+
+/// The peer acknowledged our SETTINGS: shrink the streams it opened under the default window by
+/// the same difference it applies on its side (RFC 9113 §6.9.2), possibly below zero, and top
+/// up credit no later release would return.
+priv fn h2_recv_settled(mut c: H2Conn, mut out: std.bytes.Bytes) {
+    let limit: u32 = h2_stream_limit(c.cfg)
+    if limit >= H2_WINDOW { return }
+    let cut: i64 = (H2_WINDOW - limit).to_i64()
+    for s in mut c.streams {
+        if s.incoming is .Complete { continue }
+        s.recv_window -= cut
+        if limit > 0u32 && s.recv_window <= (limit / 2u32).to_i64() { h2_stream_top_up(mut s, limit, mut out) }
+    }
+}
+
 priv fn h2_next_conn_id() -> u64 {
     let id: u64 = std.sync.next_unique_id()
     if id == 0u64 { std.sync.next_unique_id() } else { id }
@@ -889,6 +914,7 @@
         if p.len() != 0 { fail h2_error(0, .FrameSize) }
         if c.settings_ack { fail h2_error(0, .Protocol) }
         c.settings_ack = true
+        h2_recv_settled(mut c, mut out)
         return
     }
     if p.len() % 6 != 0 { fail h2_error(0, .FrameSize) }
--- a/pkg/http/h2/recv.blood
+++ b/pkg/http/h2/recv.blood
@@ -81,12 +81,12 @@
     } else if smeta.length is .Some(decl) {
         if actual > decl || (end && actual != decl) { return H2DataSliceRes { kind: 2u8, stream: id, err_code: .Protocol } }
     }
-    let swin: u32 = s.recv_window
-    if wire > swin { return H2DataSliceRes { kind: 2u8, stream: id, err_code: .FlowControl } }
-    let new_swin: u32 = swin - wire
+    let swin: i64 = s.recv_window
+    if wire > 0u32 && wire.to_i64() > swin { return H2DataSliceRes { kind: 2u8, stream: id, err_code: .FlowControl } }
+    let new_swin: i64 = swin - wire.to_i64()
     let pad_u32: u32 = wire - n.to_u32()
     if !end && pad_u32 > 0u32 {
-        new_swin += pad_u32
+        new_swin += pad_u32.to_i64()
         h2_control(mut out, .WindowUpdate, id, pad_u32)
     }
     s.recv_window = new_swin
@@ -334,7 +334,7 @@
         c.last_request = id
         if c.active() >= c.cfg.max_streams.to_u64() { fail h2_error(id, .RefusedStream) }
         let window = c.peer_window
-        h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_limit(c.cfg) })
+        h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_credit(c) })
     } else {
         if h2_recently_reset(c, id) { return false }
         if c.role is .Client && id & 1 == 0 { fail h2_error(0, .Protocol) }
@@ -346,7 +346,7 @@
             c.last_request = id
             if c.active() >= c.cfg.max_streams.to_u64() { fail h2_error(id, .RefusedStream) }
             let window = c.peer_window
-            h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_limit(c.cfg) })
+            h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_credit(c) })
         } else if h2_recently_closed(c, id) {
             fail h2_error(0, .StreamClosed)
         } else {
@@ -882,7 +882,7 @@
         c.last_request = id
         if c.active() >= c.cfg.max_streams.to_u64() { fail h2_error(id, .RefusedStream) }
         let window = c.peer_window
-        h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_limit(c.cfg) })
+        h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_credit(c) })
     } else if h2_recently_closed(c, id) {
         fail h2_error(0, .StreamClosed)
     } else {
@@ -990,6 +990,17 @@
     }
 }
 
+/// [[h2_debit]] for one stream, whose credit goes negative when our SETTINGS shrink it.
+@inline(always)
+priv fn h2_debit_stream(mut window: i64, id: u32, n: u32, replenish: bool, target: u32, mut out: std.bytes.Bytes) fails { H2Error } {
+    if n > 0u32 && n.to_i64() > window { fail h2_error(id, .FlowControl) }
+    window -= n.to_i64()
+    if replenish && target > 0u32 && window <= (target / 2u32).to_i64() {
+        h2_control(mut out, .WindowUpdate, id, (target.to_i64() - window).to_u32())
+        window = target.to_i64()
+    }
+}
+
 priv fn h2_data(mut c: H2Conn, flags: H2Flags, id: u32, p: [u8], mut out: std.bytes.Bytes, mut made_progress: bool) -> Option<H2RecvEvent> fails { H2Error } {
     let (start, stop) = h2_payload(flags, p)?
     // Padding consumes credit but is neither content nor Content-Length.
@@ -1024,7 +1035,7 @@
             h2_decline(mut c, i, 413, end, mut out)?
             return .None
         }
-        h2_debit(mut c.streams[i].recv_window, id, wire, !end, h2_stream_limit(c.cfg), mut out)?
+        h2_debit_stream(mut c.streams[i].recv_window, id, wire, !end, h2_stream_limit(c.cfg), mut out)?
         c.streams[i].message.body.push_bytes(p[start..stop])
         c.recv_buffered_total += n
         if n > 0 { made_progress = true }
@@ -1033,10 +1044,10 @@
     }
     // Streaming: connection credit is replenished on acceptance; stream credit is withheld
     // until the application releases consumed payload bytes.
-    h2_debit(mut c.streams[i].recv_window, id, wire, false, h2_stream_limit(c.cfg), mut out)?
+    h2_debit_stream(mut c.streams[i].recv_window, id, wire, false, h2_stream_limit(c.cfg), mut out)?
     let pad = wire - n.to_u32()
     if !end && pad > 0 {
-        c.streams[i].recv_window += pad
+        c.streams[i].recv_window += pad.to_i64()
         h2_control(mut out, .WindowUpdate, id, pad)
     }
     if n > 0 { c.streams[i].recv_held += n }
--- a/pkg/http/h2/send.blood
+++ b/pkg/http/h2/send.blood
@@ -304,7 +304,7 @@
     if !authority { fail h2_error(id, .Protocol) }
     c.last_request = id
     let window = c.peer_window
-    let slot = h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_limit(c.cfg), meta })
+    let slot = h2_stream_push(mut c, H2Stream { id, send_window: window, recv_window: h2_stream_credit(c), meta })
     h2_enqueue(mut c, slot, move message, mut out)
     id
 }
@@ -363,7 +363,7 @@
     c.last_request = id
     let window = c.peer_window
     let _ = h2_stream_push(mut c, H2Stream {
-        id, send_window: window, recv_window: h2_stream_limit(c.cfg),
+        id, send_window: window, recv_window: h2_stream_credit(c),
         outgoing, meta, out_length, out_end, out_no_content,
     })
     h2_emit(mut c, id, headers, end_stream, mut out)
@@ -508,7 +508,7 @@
     if consumed == 0 { return }
     if consumed > c.streams[slot].recv_held { fail h2_error(id, .FlowControl) }
     c.streams[slot].recv_held -= consumed
-    c.streams[slot].recv_window += consumed.to_u32()
+    c.streams[slot].recv_window += consumed.to_i64()
     h2_control(mut out, .WindowUpdate, id, consumed.to_u32())
 }
 
@@ -521,14 +521,17 @@
     if consumed > held { fail h2_error(id, .FlowControl) }
     let new_held: u64 = held - consumed
     s.recv_held = new_held
-    let rwin: u32 = s.recv_window
-    if target > 0u32 && rwin <= (target >> 1) {
-        let avail: u64 = rwin.to_u64() + new_held
-        if avail < target.to_u64() {
-            let delta = (target.to_u64() - avail).to_u32()
-            s.recv_window = rwin + delta
-            h2_control(mut out, .WindowUpdate, id, delta)
-        }
+    let rwin: i64 = s.recv_window
+    if target > 0u32 && rwin <= (target >> 1).to_i64() { h2_stream_top_up(mut s, target, mut out) }
+}
+
+/// Raise `s` back to `target` receive credit, counting bytes the application still holds.
+@inline(always)
+priv fn h2_stream_top_up(mut s: H2Stream, target: u32, mut out: std.bytes.Bytes) {
+    let delta: i64 = target.to_i64() - s.recv_window - s.recv_held.to_i64()
+    if delta > 0i64 {
+        s.recv_window += delta
+        h2_control(mut out, .WindowUpdate, s.id, delta.to_u32())
     }
 }
 
--- a/pkg/http/h2_stream_tests.blood
+++ b/pkg/http/h2_stream_tests.blood
@@ -386,7 +386,7 @@
     let at: u64 = 0
     let id = client.open_stream(h2_s_headers("/window"), false, mut cwire)?
     let .Some(H2StreamEvent.Headers { stream: opened, .. }) = server.receive_stream(cwire.view_of(), mut at, mut swire)? else { assert false; return }
-    assert opened == id && server.streams[0].recv_window == H2_STREAM_WINDOW
+    assert opened == id && server.streams[0].recv_window == H2_STREAM_WINDOW.to_i64()
     cwire.clear()
     at = 0
     let payload: str = std.text.repeat("w", 70_000)
@@ -408,9 +408,9 @@
     }
     assert got == 70_000
     assert server.streams[0].recv_held == 70_000
-    assert server.streams[0].recv_window == H2_STREAM_WINDOW - 70_000
+    assert server.streams[0].recv_window == H2_STREAM_WINDOW.to_i64() - 70_000
     server.release_stream_capacity(id, 70_000, mut swire)?
-    assert server.streams[0].recv_held == 0 && server.streams[0].recv_window == H2_STREAM_WINDOW
+    assert server.streams[0].recv_held == 0 && server.streams[0].recv_window == H2_STREAM_WINDOW.to_i64()
     let cat: u64 = 0
     assert client.receive_stream(swire.view_of(), mut cat, mut cwire)? is .None
     assert client.streams[0].send_window == H2_STREAM_WINDOW.to_i64()
@@ -2121,3 +2121,67 @@
     at = 0
     assert (try server.receive_grpc(idle.view_of(), mut at, mut sw)) is .Err(H2Error { stream: 0, code: .EnhanceYourCalm })
 }
+
+priv fn h2_s_early(mode: H2Mode) -> H2Conn fails { H2Error } {
+    let cfg = H2Config { mode, initial_stream_window: 1000 }
+    let cwire = std.bytes.Bytes.new()
+    let swire = std.bytes.Bytes.new()
+    let _ = H2Conn.open(.Client, H2Config {}, mut cwire)
+    let server = H2Conn.open(.Server, cfg, mut swire)
+    let at: u64 = 0
+    if mode is .Buffered {
+        assert server.receive(cwire.view_of(), mut at, mut swire)? is .None
+    } else {
+        assert server.receive_stream(cwire.view_of(), mut at, mut swire)? is .None
+    }
+    server
+}
+
+/// HEADERS plus 1,500 bytes of DATA from a client that has not read our SETTINGS yet.
+priv fn h2_s_early_wire() -> std.bytes.Bytes {
+    let head = std.bytes.Bytes.new()
+    hpack_encode(h2_s_headers("/early"), true, mut head)
+    let wire = std.bytes.Bytes.new()
+    h2_prefix(mut wire, .Headers, H2Flags.none().with_end_headers(), 1, head.len())
+    wire.push_bytes(head.view_of())
+    h2_prefix(mut wire, .Data, H2Flags.none(), 1, 1500)
+    wire.push_str(std.text.repeat("e", 1500))
+    wire
+}
+
+test "HTTP/2 a smaller stream window binds only after the peer acknowledges SETTINGS" {
+    let ack = std.bytes.Bytes.new()
+    h2_prefix(mut ack, .Settings, H2_ACK, 0, 0)
+    let more = std.bytes.Bytes.new()
+    h2_prefix(mut more, .Data, H2Flags.none(), 1, 1001)
+    more.push_str(std.text.repeat("m", 1001))
+    let wire = h2_s_early_wire()
+    let out = std.bytes.Bytes.new()
+
+    // Buffered: accepted, then cut to 1000 - 1500 and topped up by 1500.
+    let server = h2_s_early(.Buffered)?
+    let at: u64 = 0
+    assert server.receive(wire.view_of(), mut at, mut out)? is .None
+    assert out.len() == 0 && server.active() == 1
+    at = 0
+    assert server.receive(ack.view_of(), mut at, mut out)? is .None
+    assert out.len() == 13 && out.byte(3) == H2FrameKind.WindowUpdate.to_u8()
+    assert h2_id(out.view_of(), 5) == 1 && h2_word(out.view_of(), 9) == 1500
+    out.clear()
+    at = 0
+    let late: Option<H2Error> = try { let _ = server.receive(more.view_of(), mut at, mut out)?; .None } catch { e => .Some(e) }
+    assert late is .Some(H2Error { stream: 1, code: .FlowControl })
+    out.clear()
+
+    // Streaming: the credit stays owed until the application releases it.
+    let live = h2_s_early(.Streaming)?
+    at = 0
+    assert live.receive_stream(wire.view_of(), mut at, mut out)? is .Some(H2StreamEvent.Headers { .. })
+    let .Some(H2StreamEvent.Data { bytes, .. }) = live.receive_stream(wire.view_of(), mut at, mut out)? else { assert false; return }
+    assert bytes.len() == 1500 && out.len() == 0
+    at = 0
+    assert live.receive_stream(ack.view_of(), mut at, mut out)? is .None
+    assert out.len() == 0
+    live.release_stream_capacity(1, 1500, mut out)?
+    assert live.streams[0].recv_window == 1000 && h2_word(out.view_of(), 9) == 1500
+}
```
