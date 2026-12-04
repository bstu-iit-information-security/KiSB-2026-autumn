package main

import (
	"encoding/binary"
	"encoding/hex"
	"errors"
	"math/bits"
)

const scalarBits = 256

// Младшее слово имеет индекс 0. Четыре слова хранятся внутри значения.
type uint256 [4]uint64

var zero uint256
var one = uint256{1}

func parseHex(text string) (uint256, error) {
	var raw [32]byte
	if len(text) != hex.EncodedLen(len(raw)) {
		return zero, errors.New("ожидалось ровно 64 hex-символа")
	}
	if _, err := hex.Decode(raw[:], []byte(text)); err != nil {
		return zero, err
	}
	return fromBytes(raw), nil
}

func hexConstant(text string) uint256 {
	result, err := parseHex(text)
	if err != nil {
		panic(err)
	}
	return result
}

func fromBytes(data [32]byte) (result uint256) {
	for i := range result {
		result[i] = binary.BigEndian.Uint64(data[(3-i)*8:])
	}
	return result
}

func (x uint256) bytes() (result [32]byte) {
	for i, word := range x {
		binary.BigEndian.PutUint64(result[(3-i)*8:], word)
	}
	return result
}

func (x uint256) hex() string {
	raw := x.bytes()
	return hex.EncodeToString(raw[:])
}

func (x uint256) bit(i int) uint64 {
	return (x[i/64] >> (uint(i) % 64)) & 1
}

func zeroBit(x uint64) uint64 {
	return 1 ^ ((x | (0 - x)) >> 63)
}

func equalWord(x, y uint256) uint64 {
	var diff uint64
	for i := range x {
		diff |= x[i] ^ y[i]
	}
	return zeroBit(diff)
}

func selectWord(x, y uint256, choice uint64) (result uint256) {
	mask := 0 - choice
	for i := range result {
		result[i] = x[i] ^ ((x[i] ^ y[i]) & mask)
	}
	return result
}

func subtract(x, y uint256) (result uint256, borrow uint64) {
	for i := range result {
		result[i], borrow = bits.Sub64(x[i], y[i], borrow)
	}
	return result, borrow
}

func lessBit(x, y uint256) uint64 {
	_, borrow := subtract(x, y)
	return borrow
}

func selectPoint(p, q point, choice uint64) point {
	return point{
		selectWord(p.x, q.x, choice),
		selectWord(p.y, q.y, choice),
		selectWord(p.z, q.z, choice),
	}
}

// Сравнивает обе пары нормализованных перекрёстных координат. Acc
// проходит все восемь слов, включая случай несовпадения первого слова.
//
//go:noinline
func equalCoordinates(x1, y1, x2, y2 uint256) uint64 {
	var acc uint64
	for i := range x1 {
		acc |= (x1[i] ^ x2[i]) | (y1[i] ^ y2[i])
	}
	return zeroBit(acc)
}

func (c curve) equalPoints(p, q point) uint64 {
	x1, y1, x2, y2 := c.crossCoordinates(p, q)
	same := equalCoordinates(x1, y1, x2, y2)
	pInfinity, qInfinity := p.atInfinity(), q.atInfinity()
	return (pInfinity & qInfinity) | ((1 ^ (pInfinity | qInfinity)) & same)
}

// Слева направо: общий граф операций для обоих значений каждого бита.
func (c curve) secureMultiply(p point, scalar uint256) point {
	r0, r1 := infinity, p
	for i := scalarBits - 1; i >= 0; i-- {
		bit := scalar.bit(i)
		low, high := selectPoint(r0, r1, bit), selectPoint(r1, r0, bit)
		sum, doubled := c.add(low, high), c.double(low)
		r0, r1 = selectPoint(doubled, sum, bit), selectPoint(sum, doubled, bit)
	}
	return r0
}
