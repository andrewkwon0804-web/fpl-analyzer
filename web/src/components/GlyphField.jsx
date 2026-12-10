// Full-page background: the pitch at night. Very faint mowing stripes, darker towards the
// edges, with one wash of floodlight from the top. Plain CSS, so it costs nothing to draw.
export default function GlyphField() {
  return <div aria-hidden className="pitch-night pointer-events-none fixed inset-0 z-0" />;
}
