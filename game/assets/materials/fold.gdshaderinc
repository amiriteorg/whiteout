// The camera sees 2600 m. What is further off is drawn nearer, on the line from the eye, which looks the same: behind the first ring of
// mountains (2300 m) and before the ranges after it, which are drawn from 2440 m on (Atmosphere.RANGES).
vec3 folded(vec3 at, vec3 eye) {
	float far = distance(at, eye);
	return far < 2300.0 ? at : eye + (at - eye) / far * (2300.0 + 135.0 * (1.0 - exp((2300.0 - far) / 600.0)));
}
