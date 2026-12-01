package kernel

import (
	"math"
	"reflect"
	"testing"
)

func TestHistogram16(t *testing.T) {
	counts, err := Histogram16([]uint8{0, 15, 0, 3})
	if err != nil || counts[0] != 2 || counts[15] != 1 || counts[3] != 1 {
		t.Fatalf("counts=%v, err=%v", counts, err)
	}
	for _, v := range []uint8{16, 255} {
		if counts, err := Histogram16([]uint8{0, v}); err == nil || counts != [16]uint64{} {
			t.Fatalf("out of domain %d: counts=%v err=%v", v, counts, err)
		}
	}
	if counts, err := Histogram16(nil); err != nil || counts != [16]uint64{} {
		t.Fatalf("nil: %v %v", counts, err)
	}
}

func TestCalibrate(t *testing.T) {
	p := Calibration{Gain: 2, Bias: 1, Min: 0, Max: 10}
	src := []float32{-2, 1, 9}
	got, err := Calibrate(src, p)
	if err != nil || !reflect.DeepEqual(got, []float32{0, 3, 10}) {
		t.Fatalf("got=%v, err=%v", got, err)
	}
	if !reflect.DeepEqual(src, []float32{-2, 1, 9}) {
		t.Fatal("source mutated")
	}
	got[0] = 99
	if src[0] == 99 {
		t.Fatal("output aliases source")
	}
	got, err = Calibrate(nil, p)
	if err != nil || got == nil || len(got) != 0 {
		t.Fatalf("nil input: got=%v err=%v", got, err)
	}
}

func TestCalibrateNonFiniteAndRange(t *testing.T) {
	valid := Calibration{Gain: 2, Bias: 1, Min: 0, Max: 10}
	cases := []struct {
		name string
		src  []float32
		p    Calibration
	}{
		{"nan input", []float32{1, float32(math.NaN())}, valid},
		{"inf input", []float32{float32(math.Inf(-1))}, valid},
		{"overflow intermediate", []float32{math.MaxFloat32}, Calibration{Gain: 2, Min: 0, Max: 10}},
		{"nan gain", []float32{1}, Calibration{Gain: float32(math.NaN()), Min: 0, Max: 10}},
		{"inf bound", []float32{1}, Calibration{Gain: 1, Min: 0, Max: float32(math.Inf(+1))}},
		{"inverted range", []float32{1}, Calibration{Gain: 1, Min: 2, Max: 1}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			out, err := Calibrate(tc.src, tc.p)
			if out != nil || err == nil {
				t.Fatalf("expected nil+error, got=%v err=%v", out, err)
			}
		})
	}
}
