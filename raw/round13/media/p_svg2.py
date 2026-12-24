exec(open('/home/a3090/blood-r13/lanes/media/p_svg.py').read().split("w=sys.argv")[0])
w=sys.argv[1]
if w=='degen':
    ed('gradient.blood',("""               bw <= 1e-12 || bh <= 1e-12 {
                shader.valid = false
                shader.degenerate_color = last_col
                return true
            }""","""               bw <= 1e-12 || bh <= 1e-12 {
                // SVG 1.1 7.11: with no width or no height there is no unit square to map to,
                // so the paint is ignored.
                shader.valid = false
                return false
            }"""))
if w=='style':
    ed('parse.blood',("""priv fn parse_style_into(""","""/// Trims whitespace and CSS comments from both ends of `s`.
priv fn trim_css(data: [u8], s: Span) -> Span {
    let t = trim_span(data, s)
    while t.len() >= 4 && data[t.start] == '/' && data[t.start + 1] == '*' {
        let close = std.bytes.find(data, t.start + 2, t.end, "*/")
        if close >= t.end { return Span { start: t.end, end: t.end } }
        t = trim_span(data, Span { start: close + 2, end: t.end })
    }
    while t.len() >= 4 && data[t.end - 1] == '/' && data[t.end - 2] == '*' {
        let open = t.end - 3
        while open > t.start && !(data[open - 1] == '/' && data[open] == '*') { open -= 1 }
        if open == t.start { break }
        t = trim_span(data, Span { start: t.start, end: open - 1 })
    }
    t
}

/// Position of the next `;` outside a CSS comment, or `end`.
priv fn find_decl_end(data: [u8], start: u64, end: u64) -> u64 {
    let i = start
    while i < end && data[i] != ';' {
        if data[i] == '/' && i + 1 < end && data[i + 1] == '*' {
            i = std.bytes.find(data, i + 2, end, "*/")
            if i >= end { return end }
            i += 1
        }
        i += 1
    }
    i
}

priv fn parse_style_into("""),
("let semi = std.bytes.find_byte(data, i, s.end, ';')\n        let colon = std.bytes.find_byte(data, i, semi, ':')","let semi = find_decl_end(data, i, s.end)\n        let decl = trim_css(data, Span { start: i, end: semi })\n        let colon = std.bytes.find_byte(data, decl.start, decl.end, ':')"),
("        if colon < semi {\n            let k = trim_span(data, Span { start: i, end: colon })\n            let v = trim_span(data, Span { start: colon + 1, end: semi })",
"""        if colon < decl.end {
            let k = trim_css(data, Span { start: decl.start, end: colon })
            let v = trim_css(data, Span { start: colon + 1, end: decl.end })
            if v.len() > 10 && span_eq_ascii_lower(data, Span { start: v.end - 9, end: v.end }, "important") {
                let bang = trim_css(data, Span { start: v.start, end: v.end - 9 })
                if bang.len() > 1 && data[bang.end - 1] == '!' {
                    v = trim_css(data, Span { start: v.start, end: bang.end - 1 })
                }
            }"""))
