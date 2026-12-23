class_name IceDance
## The skipping game on the south end of the lake. One circle per dancer.
const MIDDLE := Vector3(22, 0, 43)
const OUT := 5.2
const RADIUS := 1.65
const ROUNDS := 3


static func circle(count: int, score: int, i: int) -> Vector3:
	var angle := TAU * score / ROUNDS if count == 1 else TAU * i / count
	return MIDDLE + Vector3(sin(angle), 0, cos(angle)) * OUT


static func windup(count: int, score: int) -> int:
	return (270 if count == 1 else 180) - score * 20
