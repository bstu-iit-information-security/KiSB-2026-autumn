package main

import "math/bits"

type field struct {
	modulus  uint256
	exponent uint256
}

func newField(modulus uint256) field {
	exponent, _ := subtract(modulus, uint256{2})
	return field{modulus, exponent}
}

func (f field) add(x, y uint256) uint256 {
	var sum uint256
	var carry uint64
	for i := range sum {
		sum[i], carry = bits.Add64(x[i], y[i], carry)
	}
	reduced, borrow := subtract(sum, f.modulus)
	return selectWord(sum, reduced, carry|(1^borrow))
}

func (f field) sub(x, y uint256) uint256 {
	result, borrow := subtract(x, y)
	mask := 0 - borrow
	var carry uint64
	for i := range result {
		result[i], carry = bits.Add64(result[i], f.modulus[i]&mask, carry)
	}
	return result
}

func (f field) mul(x, y uint256) uint256 {
	var product uint256
	for i := scalarBits - 1; i >= 0; i-- {
		product = f.add(product, product)
		product = selectWord(product, f.add(product, x), y.bit(i))
	}
	return product
}

func (f field) square(x uint256) uint256 {
	return f.mul(x, x)
}

func (f field) reduce(x uint256) uint256 {
	var result uint256
	for i := scalarBits - 1; i >= 0; i-- {
		result = f.add(f.add(result, result), uint256{x.bit(i)})
	}
	return result
}

// Теорема Ферма. Для нуля возвращается ноль; обратимость проверяет вызывающий код.
func (f field) inverse(x uint256) uint256 {
	result := one
	for i := scalarBits - 1; i >= 0; i-- {
		result = f.square(result)
		result = selectWord(result, f.mul(result, x), f.exponent.bit(i))
	}
	return result
}

type point struct {
	x, y, z uint256
}

var infinity = point{x: one, y: one}

func affine(x, y uint256) point {
	return point{x, y, one}
}

func (p point) atInfinity() uint64 {
	return equalWord(p.z, zero)
}

type curve struct {
	f, scalars field
	a, b       uint256
	g          point
}

func newCurve(p, a, b, q, x, y string) curve {
	return curve{newField(hexConstant(p)), newField(hexConstant(q)),
		hexConstant(a), hexConstant(b), affine(hexConstant(x), hexConstant(y))}
}

func tc26Curve() curve {
	// Параметры короткой формы Вейерштрасса из RFC 7836, A.2, кофактор 4.
	return newCurve(
		"FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFD97",
		"C2173F1513981673AF4892C23035A27CE25E2013BF95AA33B22C656F277E7335",
		"295F9BAE7428ED9CCC20E7C359A9D41A22FCCD9108E17BF7BA9337A6F8AE9513",
		"400000000000000000000000000000000FD8CDDFC87B6635C115AF556C360C67",
		"91E38443A5E82C0D880923425712B2BB658B9196932E02C78B2582FE742DAA28",
		"32879423AB1A0375895786C4BB46E9565FDE0B5344766740AF268ADB32322E5C",
	)
}

func (c curve) toAffine(p point) (x, y uint256) {
	f := c.f
	inverse := f.inverse(p.z)
	inverse2 := f.square(inverse)
	return f.mul(p.x, inverse2), f.mul(p.y, f.mul(inverse2, inverse))
}

func (c curve) double(p point) point {
	f := c.f
	y2 := f.square(p.y)
	xy2 := f.mul(p.x, y2)
	xy2Double := f.add(xy2, xy2)
	s := f.add(xy2Double, xy2Double)
	x2 := f.square(p.x)
	m := f.add(f.add(f.add(x2, x2), x2), f.mul(c.a, f.square(f.square(p.z))))
	x := f.sub(f.square(m), f.add(s, s))
	y4 := f.square(y2)
	y4Double := f.add(y4, y4)
	y4TimesFour := f.add(y4Double, y4Double)
	y := f.sub(f.mul(m, f.sub(s, x)), f.add(y4TimesFour, y4TimesFour))
	twiceY := f.add(p.y, p.y)
	z := f.mul(twiceY, p.z)
	return selectPoint(point{x, y, z}, infinity, equalWord(z, zero))
}

// U1, S1, U2, S2, но в порядке x1, y1, x2, y2.
func (c curve) crossCoordinates(p, q point) (uint256, uint256, uint256, uint256) {
	f := c.f
	z1Squared, z2Squared := f.square(p.z), f.square(q.z)
	return f.mul(p.x, z2Squared), f.mul(p.y, f.mul(z2Squared, q.z)),
		f.mul(q.x, z1Squared), f.mul(q.y, f.mul(z1Squared, p.z))
}

func (c curve) add(p, q point) point {
	f := c.f
	u1, s1, u2, s2 := c.crossCoordinates(p, q)
	h, r := f.sub(u2, u1), f.sub(s2, s1)
	h2 := f.square(h)
	h3, u1h2 := f.mul(h, h2), f.mul(u1, h2)
	x := f.sub(f.sub(f.square(r), h3), f.add(u1h2, u1h2))
	y := f.sub(f.mul(r, f.sub(u1h2, x)), f.mul(s1, h3))
	z := f.mul(f.mul(h, p.z), q.z)
	sameX, sameY := equalWord(h, zero), equalWord(r, zero)
	result := selectPoint(point{x, y, z}, infinity, sameX)
	result = selectPoint(result, c.double(p), sameX&sameY)
	result = selectPoint(result, q, p.atInfinity())
	return selectPoint(result, p, q.atInfinity())
}

// Double-and-Add используется только для открытых скаляров.
func (c curve) multiplyPublic(p point, scalar uint256) point {
	result := infinity
	for i := scalarBits - 1; i >= 0; i-- {
		result = c.double(result)
		if scalar.bit(i) != 0 {
			result = c.add(result, p)
		}
	}
	return result
}

func (c curve) validPublic(p point) bool {
	f := c.f
	if p.z != one || lessBit(p.x, f.modulus) == 0 || lessBit(p.y, f.modulus) == 0 {
		return false
	}
	x3 := f.mul(f.square(p.x), p.x)
	rhs := f.add(f.add(x3, f.mul(c.a, p.x)), c.b)
	return equalWord(f.square(p.y), rhs) == 1 &&
		c.multiplyPublic(p, c.scalars.modulus).atInfinity() == 1
}
