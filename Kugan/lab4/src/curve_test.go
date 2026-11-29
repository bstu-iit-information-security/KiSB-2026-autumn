package main

import (
	"math/big"
	"math/rand"
	"testing"
)

func bigValue(x uint256) *big.Int {
	raw := x.bytes()
	return new(big.Int).SetBytes(raw[:])
}

func expectBig(t *testing.T, op string, actual uint256, expected *big.Int, modulus *big.Int) {
	t.Helper()
	if bigValue(actual).Cmp(expected.Mod(expected, modulus)) != 0 {
		t.Fatalf("%s: получено %s, ожидалось %064x", op, actual.hex(), expected)
	}
}

func TestFieldAgainstBigInt(t *testing.T) {
	source := rand.New(rand.NewSource(6))
	c := tc26Curve()
	for _, f := range [...]field{c.f, c.scalars} {
		modulus := bigValue(f.modulus)
		last, _ := subtract(f.modulus, one)
		expectBig(t, "carry", f.add(last, last), new(big.Int).Lsh(bigValue(last), 1), modulus)
		expectBig(t, "borrow", f.sub(zero, last), new(big.Int).Neg(bigValue(last)), modulus)
		for i := 0; i < 16; i++ {
			raw := uint256{source.Uint64(), source.Uint64(), source.Uint64(), source.Uint64()}
			x := f.reduce(raw)
			y := f.reduce(uint256{source.Uint64(), source.Uint64(), source.Uint64(), source.Uint64()})
			xb, yb := bigValue(x), bigValue(y)
			expectBig(t, "reduce", x, bigValue(raw), modulus)
			expectBig(t, "add", f.add(x, y), new(big.Int).Add(xb, yb), modulus)
			expectBig(t, "sub", f.sub(x, y), new(big.Int).Sub(xb, yb), modulus)
			expectBig(t, "mul", f.mul(x, y), new(big.Int).Mul(xb, yb), modulus)
			if i < 2 {
				expectBig(t, "inverse", f.inverse(x), new(big.Int).ModInverse(xb, modulus), modulus)
			}
		}
	}
}

func TestProjectiveOperations(t *testing.T) {
	c := tc26Curve()
	g := c.g
	scaled := point{c.f.mul(g.x, uint256{4}), c.f.mul(g.y, uint256{8}), uint256{2}}
	opposite := affine(g.x, c.f.sub(zero, g.y))
	if c.equalPoints(g, scaled) != 1 || c.equalPoints(g, c.double(g)) != 0 ||
		c.equalPoints(g, infinity) != 0 || c.equalPoints(infinity, infinity) != 1 ||
		c.equalPoints(c.add(g, scaled), c.double(g)) != 1 ||
		c.equalPoints(c.add(g, infinity), g) != 1 ||
		c.equalPoints(c.add(infinity, g), g) != 1 ||
		c.add(g, opposite).atInfinity() != 1 {
		t.Fatal("ошибка сравнения или сложения проективных точек")
	}
	for _, scalar := range [...]uint256{zero, one, {2}, {15}, c.scalars.modulus} {
		if c.equalPoints(c.secureMultiply(g, scalar), c.multiplyPublic(g, scalar)) != 1 {
			t.Fatalf("лестница и Double-and-Add различаются при k = %s", scalar.hex())
		}
	}
	if !c.validPublic(g) || c.validPublic(infinity) || c.validPublic(affine(zero, zero)) ||
		c.validPublic(affine(c.f.modulus, g.y)) {
		t.Fatal("неверная проверка открытой точки")
	}
	// У точки (t, 0) из отображения Эдвардса порядок 2, а q нечётно.
	d := hexConstant("0605F6B7C183FA81578BC39CFAD518132B9DF62897009AF7E522C32D6DC7BFFB")
	f := c.f
	tx := f.mul(f.add(one, d), f.inverse(uint256{6}))
	if f.add(f.add(f.mul(f.square(tx), tx), f.mul(c.a, tx)), c.b) != zero ||
		c.validPublic(affine(tx, zero)) {
		t.Fatal("точка порядка 2 не была отфильтрована")
	}
}

func TestCoordinateAccumulator(t *testing.T) {
	for coordinate := 0; coordinate < 2; coordinate++ {
		for i := range zero {
			var x, y uint256
			if coordinate == 0 {
				x[i] = 1
			} else {
				y[i] = 1
			}
			if equalCoordinates(zero, zero, x, y) != 0 {
				t.Fatalf("пропущено несовпадение в координате %d, слово %d", coordinate, i)
			}
		}
	}
	if equalCoordinates(one, zero, one, zero) != 1 {
		t.Fatal("равные координаты отклонены")
	}
}

func TestRFC7091(t *testing.T) {
	if !rfc7091Vector() {
		t.Fatal("ответ не совпадает с RFC 7091")
	}
}
