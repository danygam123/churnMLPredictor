// A projected, illuminated surface drawn with SVG. The fixed geometry keeps
// the hero crisp at every screen size and avoids a continuous render loop.
function surfacePoint(t: number, u: number): [number, number] {
  const x = 250 + 730 * t + 58 * u * Math.sin(Math.PI * t);
  const y = 200 + 73 * Math.sin(2.15 * Math.PI * t - 0.8)
    + u * (30 + 85 * Math.sin(Math.PI * t))
    + 38 * Math.sin(3.1 * Math.PI * t + u * 1.8) * Math.sin(Math.PI * t);
  return [x, y];
}

function curve(points: [number, number][]) {
  return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
}

const strands = Array.from({ length: 53 }, (_, i) =>
  curve(Array.from({ length: 101 }, (_, j) => surfacePoint(j / 100, i / 26 - 1))));
const ribs = Array.from({ length: 37 }, (_, i) =>
  curve(Array.from({ length: 33 }, (_, j) => surfacePoint(i / 36, j / 16 - 1))));
const edge = curve(Array.from({ length: 101 }, (_, j) => surfacePoint(j / 100, -1)))
  + " " + Array.from({ length: 101 }, (_, j) => {
    const [x, y] = surfacePoint(1 - j / 100, 1);
    return `L${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ") + " Z";

export function WorkspaceBackdrop() {
  return <svg className="cr-hero-art" viewBox="0 0 1000 360" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <defs>
      <linearGradient id="surface-fill" x1="0" y1="0" x2="1" y2="1">
        <stop stopColor="#167a79" stopOpacity=".12"/>
        <stop offset=".38" stopColor="#42e5ca" stopOpacity=".38"/>
        <stop offset=".72" stopColor="#497cd4" stopOpacity=".28"/>
        <stop offset="1" stopColor="#9274ee" stopOpacity=".12"/>
      </linearGradient>
      <linearGradient id="surface-line" x1="0" y1="0" x2="1" y2=".5">
        <stop stopColor="#5df8d5" stopOpacity=".12"/>
        <stop offset=".35" stopColor="#9affea" stopOpacity=".92"/>
        <stop offset=".68" stopColor="#5fc9f4" stopOpacity=".85"/>
        <stop offset="1" stopColor="#a38cff" stopOpacity=".65"/>
      </linearGradient>
      <radialGradient id="hero-fade" cx=".5" cy=".5" r=".5">
        <stop stopColor="#32d8be" stopOpacity=".28"/>
        <stop offset="1" stopColor="#32d8be" stopOpacity="0"/>
      </radialGradient>
      <linearGradient id="hero-shade">
        <stop stopColor="#081827"/>
        <stop offset=".34" stopColor="#081827" stopOpacity=".93"/>
        <stop offset=".59" stopColor="#081827" stopOpacity=".1"/>
        <stop offset="1" stopColor="#081827" stopOpacity="0"/>
      </linearGradient>
    </defs>
    <ellipse cx="700" cy="150" rx="350" ry="190" fill="url(#hero-fade)"/>
    <path d={edge} fill="url(#surface-fill)"/>
    <g fill="none" stroke="url(#surface-line)" strokeWidth=".85">
      {strands.map((d, i) => <path key={i} d={d} opacity={i % 13 === 0 ? 1 : .62}/>)}
      {ribs.map((d, i) => <path key={i} d={d} opacity=".34"/>)}
    </g>
    <path d={strands[0]} fill="none" stroke="url(#surface-line)" strokeWidth="2"/>
    <path d={strands[52]} fill="none" stroke="url(#surface-line)" strokeWidth="1.5"/>
    <rect width="1000" height="360" fill="url(#hero-shade)"/>
  </svg>;
}
