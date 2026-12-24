It behaves as you describe once both patches are in. `<linearGradient color="red">` with a `stop-color="currentColor"` stop, on `dev` 06bc8114:

| stop `style` | this patch alone | with #3375 too | resvg, CairoSVG |
|---|---|---|---|
| `color:lime!important; color:blue` | blue | lime | lime |
| `color:lime; color:blue` | blue | blue | blue |
| `color:lime` | lime | lime | lime |

So the blue in the first row is the declaration priority from #3375, as you said. It never falls back to the inherited red. The two patches apply together.
