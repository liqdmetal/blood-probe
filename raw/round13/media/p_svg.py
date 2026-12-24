import sys
B='/home/a3090/blood-r13/b3/src/pkg/svg/'
def ed(f,*prs):
    s=open(B+f).read()
    for a,b,*n in prs:
        c=s.count(a); assert c==(n[0] if n else 1),(f,a[:60],c)
        s=s.replace(a,b)
    open(B+f,'w').write(s)
w=sys.argv[1]
if w=='grad':
    ed('svg.blood',("""    if find_attr(data, attrs, "x1") is .Some(s) {
        let st_s = trim_span(data, s)
        let v = parse_grad_coord""","""    // `x2` defaults to 100%, which in user space is the viewport width.
    if g.units is .UserSpaceOnUse { g.x2 = vp.ref_w }
    if find_attr(data, attrs, "x1") is .Some(s) {
        let st_s = trim_span(data, s)
        let v = parse_grad_coord"""),
    ("""                    grads[c].has_units = true
""","""                    grads[c].has_units = true
                    if grads[c].units is .UserSpaceOnUse && !grads[c].has_x2 { grads[c].x2 = grads[c].ref_w }
"""))
if w=='bbox':
    s=open(B+'path.blood').read()
    i=s.index("/// Computes the control-point bounding box in user space.");j=s.index("/// Parses an SVG arc flag")
    s=s[:i]+"""/// Includes the points where one axis of a cubic turns around inside `0 < t < 1`.
priv fn bbox_cubic_axis(mut b: BBox, x0: f64, y0: f64, x1: f64, y1: f64, x2: f64, y2: f64, x3: f64, y3: f64, use_x: bool) {
    let (p0, p1, p2, p3) = if use_x { (x0, x1, x2, x3) } else { (y0, y1, y2, y3) }
    let qa = p3 - 3.0 * p2 + 3.0 * p1 - p0
    let qb = 2.0 * (p2 - 2.0 * p1 + p0)
    let qc = p1 - p0
    let disc = qb * qb - 4.0 * qa * qc
    if !(disc >= 0.0) { return }
    // The stable form keeps both roots accurate when `qa` is (near) zero.
    let r = std.f64.sqrt(disc)
    let q = -0.5 * (if qb < 0.0 { qb - r } else { qb + r })
    let ts: [f64; 2] = [q / qa, qc / q]
    for t in ts {
        if t > 0.0 && t < 1.0 {
            let u = 1.0 - t
            let c0 = u * u * u
            let c1 = 3.0 * u * u * t
            let c2 = 3.0 * u * t * t
            let c3 = t * t * t
            bbox_include(mut b, c0 * x0 + c1 * x1 + c2 * x2 + c3 * x3, c0 * y0 + c1 * y1 + c2 * y2 + c3 * y3)
        }
    }
}

priv fn bbox_cubic(mut b: BBox, x0: f64, y0: f64, x1: f64, y1: f64, x2: f64, y2: f64, x3: f64, y3: f64) {
    bbox_include(mut b, x3, y3)
    bbox_cubic_axis(mut b, x0, y0, x1, y1, x2, y2, x3, y3, true)
    bbox_cubic_axis(mut b, x0, y0, x1, y1, x2, y2, x3, y3, false)
}

/// Computes the tight geometry bounding box in user space (curve extrema, not control points).
pub fn path_bbox(p: PathBuf) -> BBox {
    let b = bbox_empty()
    let px: f64 = 0.0
    let py: f64 = 0.0
    let sx: f64 = 0.0
    let sy: f64 = 0.0
    for cmd in p.cmds {
        match cmd {
            .Move { x, y } => {
                bbox_include(mut b, x, y)
                px = x; py = y; sx = x; sy = y
            }
            .Line { x, y } => {
                bbox_include(mut b, x, y)
                px = x; py = y
            }
            .Quad { cx, cy, x, y } => {
                let k = 2.0 / 3.0
                bbox_cubic(mut b, px, py, px + k * (cx - px), py + k * (cy - py), x + k * (cx - x), y + k * (cy - y), x, y)
                px = x; py = y
            }
            .Cubic { c1x, c1y, c2x, c2y, x, y } => {
                bbox_cubic(mut b, px, py, c1x, c1y, c2x, c2y, x, y)
                px = x; py = y
            }
            .Close => { px = sx; py = sy }
        }
    }
    b
}

"""+s[j:]
    open(B+'path.blood','w').write(s)
if w=='join':
    ed('stroke.blood',("""    priv curve_stack: Vec<f64>,
}""","""    priv curve_stack: Vec<f64>,
    /// `smooth[i]` marks `pts[i]` as an interior point of a flattened curve, not a path vertex.
    priv smooth: Vec<bool>,
}"""),("""        curve_stack: Vec.with_capacity<f64>(0),
    }""","""        curve_stack: Vec.with_capacity<f64>(0),
        smooth: Vec.with_capacity<bool>(256),
    }"""),
    ("""            push_unique_pt(mut sc.pts, cx3, cy3, eps)
""","""            push_unique_pt(mut sc.pts, cx3, cy3, eps)
            while sc.smooth.len() < sc.pts.len() { sc.smooth.push(sp >= 8) }
"""),
    ("""        push_unique_pt(mut sc.pts, stack[sp + 6], stack[sp + 7], eps)
""","""        push_unique_pt(mut sc.pts, stack[sp + 6], stack[sp + 7], eps)
        while sc.smooth.len() < sc.pts.len() { sc.smooth.push(sp >= 8) }
"""),
    ("""    if cubic_is_flat(x0, y0, x1, y1, x2, y2, x3, y3, limit) {""","""    // Points pushed since the last curve are path vertices.
    while sc.smooth.len() < sc.pts.len() { sc.smooth.push(false) }
    if cubic_is_flat(x0, y0, x1, y1, x2, y2, x3, y3, limit) {"""),
    ("""    tol: f64,
) {
    let cross =""","""    tol: f64,
    smooth: bool,
) {
    // A flattened curve has no corners; `stroke-linejoin` applies to path vertices only.
    let join: LineJoin = if smooth { .Round } else { st.join }
    let cross ="""),
    ("st.join, st.miter_limit","join, st.miter_limit",2),
    ("""            emit_join_pair(mut sc, curr, n_prev, n_next, hw, st, tol)""","""            let smooth = i < sc.smooth.len() && sc.smooth[i]
            emit_join_pair(mut sc, curr, n_prev, n_next, hw, st, tol, smooth)"""),
    ("""            emit_join_pair(mut sc, sc.pts[i], n_prev, n_next, hw, st, tol)""","""            let smooth = i < sc.smooth.len() && sc.smooth[i]
            emit_join_pair(mut sc, sc.pts[i], n_prev, n_next, hw, st, tol, smooth)"""),
    ("""        pts.clear()
        pts.push(Pt { x: sx""","""        pts.clear()
        smooth.clear()
        pts.push(Pt { x: sx"""),
    ("""    mut pts: Vec<Pt>, mut has_sub""","""    mut pts: Vec<Pt>, mut smooth: Vec<bool>, mut has_sub"""),
    ("resume_stroke_sub(mut sc.pts, ","resume_stroke_sub(mut sc.pts, mut sc.smooth, ",3),
    ("sc.pts.clear()\n","sc.pts.clear(); sc.smooth.clear()\n",3))
if w=='vp':
    ed('svg.blood',("""    pub pushed_ancestor: bool,
}""","""    pub pushed_ancestor: bool,
    /// Size of the nearest viewport in user units, the reference for percentages.
    pub ref_w: f64,
    pub ref_h: f64,
    /// `width`/`height` of the referencing `<use>` (NaN when absent), consumed by its target.
    pub use_w: f64,
    pub use_h: f64,
}"""),("""        pushed_ancestor: false,
    }""","""        pushed_ancestor: false,
        ref_w: 0.0,
        ref_h: 0.0,
        use_w: std.f64.NAN,
        use_h: std.f64.NAN,
    }"""),
("""                    root.transform = vp.root_tf
""","""                    root.transform = vp.root_tf
                    root.ref_w = vp.ref_w
                    root.ref_h = vp.ref_h
"""),
("""                st.pushed_ancestor = false
                if single""","""                st.pushed_ancestor = false
                let use_w = st.use_w
                let use_h = st.use_h
                st.use_w = std.f64.NAN
                st.use_h = std.f64.NAN
                if single"""),
("apply_element_attrs(data, attrs, vp.ref_w, vp.ref_h, mut st, mut","apply_element_attrs(data, attrs, st.ref_w, st.ref_h, mut st, mut"),
("""                let elem_op = st.group_opacity

""","""                let elem_op = st.group_opacity
                let is_use_target = single_element && rel_depth == 0
                if span_eq(data, tag, "svg") || (is_use_target && span_eq(data, tag, "symbol")) {
                    enter_viewport(data, attrs, use_w, use_h, mut st)
                }

"""),
('attr_len(data, attrs, "x", vp.ref_w, 0.0)\n                        let uy = attr_len(data, attrs, "y", vp.ref_h, 0.0)','attr_len(data, attrs, "x", st.ref_w, 0.0)\n                        let uy = attr_len(data, attrs, "y", st.ref_h, 0.0)'),
("""                                    use_st.group_opacity = 1.0
""","""                                    use_st.group_opacity = 1.0
                                    use_st.use_w = attr_len(data, attrs, "width", st.ref_w, std.f64.NAN)
                                    use_st.use_h = attr_len(data, attrs, "height", st.ref_h, std.f64.NAN)
"""),
("build_shape_into(data, tag, attrs, vp, mut ctx.path","build_shape_into(data, tag, attrs, local_viewport(vp, st), mut ctx.path"),
("""priv fn render_subtree(
""","""/// `vp` with percentages resolved against the nearest enclosing viewport.
priv fn local_viewport(vp: Viewport, st: RenderState) -> Viewport {
    Viewport { width: vp.width, height: vp.height, root_tf: vp.root_tf, ref_w: st.ref_w, ref_h: st.ref_h }
}

/// Establishes the viewport of a nested `<svg>` or a `<symbol>` instance: its position, its size
/// (overridden by the `width`/`height` of the referencing `<use>`) and its `viewBox`.
priv fn enter_viewport(data: [u8], attrs: [XmlAttr], use_w: f64, use_h: f64, mut st: RenderState) {
    let x = attr_len(data, attrs, "x", st.ref_w, 0.0)
    let y = attr_len(data, attrs, "y", st.ref_h, 0.0)
    let w = if use_w.is_finite() { use_w } else { attr_len(data, attrs, "width", st.ref_w, st.ref_w) }
    let h = if use_h.is_finite() { use_h } else { attr_len(data, attrs, "height", st.ref_h, st.ref_h) }
    if !(w > 0.0) || !(h > 0.0) {
        st.display_none = true
        return
    }
    let tf = tf_translate(x, y)
    st.ref_w = w
    st.ref_h = h
    if find_attr(data, attrs, "viewBox") is .Some(vbs) {
        if parse_viewbox(data, vbs) is .Some(vb) {
            let par = find_attr(data, attrs, "preserveAspectRatio")
            if vb.2 > 0.0 && vb.3 > 0.0 {
                tf = tf_mul(tf, compute_viewbox_tf(data, par, vb.0, vb.1, vb.2, vb.3, w, h))
                st.ref_w = vb.2
                st.ref_h = vb.3
            }
        }
    }
    let composed = tf_mul(st.transform, tf)
    if composed.is_finite() { st.transform = composed }
}

priv fn render_subtree(
"""))
