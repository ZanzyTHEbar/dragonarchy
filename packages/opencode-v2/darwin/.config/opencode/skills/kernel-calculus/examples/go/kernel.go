// Package kernel contains contract-oriented reference examples for KΛ.
// It is intentionally tiny: no generic pipeline framework, no unsafe code.
package kernel

import (
	"fmt"
	"math"
)

// Histogram16 returns an all-or-nothing count of category values in [0,15].
// Arbitrary uint8 input is accepted; an out-of-range value is an error.
func Histogram16(data []uint8) ([16]uint64, error) {
	var counts [16]uint64
	for i, category := range data {
		if category >= uint8(len(counts)) {
			return [16]uint64{}, fmt.Errorf("category[%d]=%d: out of [0,15]", i, category)
		}
		counts[category]++
	}
	return counts, nil
}

type Calibration struct {
	Gain, Bias float32
	Min, Max   float32
}

func finite(x float32) bool {
	return !math.IsInf(float64(x), 0) && !math.IsNaN(float64(x))
}

// Calibrate returns a newly allocated output (even for nil/empty input).
// All input and parameter values must be finite; the calibrated intermediate
// must also be finite. Invalid inputs return nil+error, without modifying src.
// A separate validation pass avoids committing result memory for invalid
// input at the cost of another scan for successful input. The caller must not
// mutate src concurrently; no aliasing is possible with the new output.
func Calibrate(src []float32, p Calibration) ([]float32, error) {
	if !finite(p.Gain) || !finite(p.Bias) || !finite(p.Min) || !finite(p.Max) || p.Min > p.Max {
		return nil, fmt.Errorf("invalid calibration")
	}
	for i, x := range src {
		if !finite(x) || !finite(x*p.Gain+p.Bias) {
			return nil, fmt.Errorf("non-finite sample at %d", i)
		}
	}
	out := make([]float32, len(src))
	for i, x := range src {
		x = x*p.Gain + p.Bias
		if x < p.Min {
			x = p.Min
		}
		if x > p.Max {
			x = p.Max
		}
		out[i] = x
	}
	return out, nil
}
