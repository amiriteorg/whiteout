// Light in this picture comes in flat tones with an edge between them, as it does in cut paper or a painted film cel.
// Every material that is lit takes its tones from here, so that a face, a rock and the snow under them agree.

// From one tone to the next at `at`. `soft` is half the width of the edge: enough to be smooth, too little to be a gradient.
float tone(float x, float at, float soft) {
	return smoothstep(at - soft, at + soft, x);
}

// Lamplight and firelight fall off in three pools instead of a glow.
float pools(float x, float ragged) {
	x += ragged * 0.10;
	return 0.16 * tone(x, 0.05, 0.03) + 0.34 * tone(x, 0.20, 0.03) + 0.50 * tone(x, 0.48, 0.035);
}
