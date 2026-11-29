package main

import (
	"crypto/rand"
	"errors"
	"math/bits"
)

type signature struct {
	r, s uint256
}

func scalarValid(x, q uint256) uint64 {
	return (1 ^ equalWord(x, zero)) & lessBit(x, q)
}

// Равномерный выбор: берём первого из 96 допустимых кандидатов.
// Верхний бит маскируется только для 255-битного q набора TC26.
func randomScalar(q uint256) (uint256, error) {
	const candidates = 96
	var raw [32 * candidates]byte
	if _, err := rand.Read(raw[:]); err != nil {
		return zero, err
	}
	highMask := ^uint64(0) >> bits.LeadingZeros64(q[3])
	var result uint256
	var found uint64
	for i := 0; i < candidates; i++ {
		candidate := fromBytes([32]byte(raw[i*32 : (i+1)*32]))
		candidate[3] &= highMask
		valid := scalarValid(candidate, q)
		result = selectWord(result, candidate, valid&(1^found))
		found |= valid
	}
	if found == 0 {
		return zero, errors.New("не получен допустимый скаляр")
	}
	return result, nil
}

func (c curve) publicKey(d uint256) (point, error) {
	if scalarValid(d, c.scalars.modulus) == 0 {
		return infinity, errors.New("закрытый ключ должен лежать в диапазоне 1…q−1")
	}
	return c.secureMultiply(c.g, d), nil
}

// ECDH возвращает сырую x-координату для учебного сравнения.
func (c curve) sharedPoint(d uint256, peer point) (point, error) {
	if !c.validPublic(peer) {
		return infinity, errors.New("некорректный открытый ключ или точка вне подгруппы")
	}
	if scalarValid(d, c.scalars.modulus) == 0 {
		return infinity, errors.New("закрытый ключ должен лежать в диапазоне 1…q−1")
	}
	shared := c.secureMultiply(peer, d)
	if shared.atInfinity() == 1 {
		return infinity, errors.New("общая точка на бесконечности")
	}
	return shared, nil
}

func (c curve) effectiveHash(hash uint256) uint256 {
	e := c.scalars.reduce(hash)
	return selectWord(e, one, equalWord(e, zero))
}

// Известный k передаётся сюда только внутренним контрольным вектором.
func (c curve) signatureCandidate(d, e, k uint256) signature {
	cPoint := c.secureMultiply(c.g, k)
	x, _ := c.toAffine(cPoint)
	f := c.scalars
	r := f.reduce(x)
	return signature{r, f.add(f.mul(r, d), f.mul(k, e))}
}

func (c curve) sign(d, hash uint256) (signature, error) {
	q := c.scalars.modulus
	if scalarValid(d, q) == 0 {
		return signature{}, errors.New("закрытый ключ должен лежать в диапазоне 1…q−1")
	}
	e := c.effectiveHash(hash)
	for {
		k, err := randomScalar(q)
		if err != nil {
			return signature{}, err
		}
		signed := c.signatureCandidate(d, e, k)
		if (scalarValid(signed.r, q) & scalarValid(signed.s, q)) == 1 {
			return signed, nil
		}
	}
}

func (c curve) verify(public point, hash uint256, signed signature) bool {
	f := c.scalars
	if (scalarValid(signed.r, f.modulus)&scalarValid(signed.s, f.modulus)) == 0 ||
		!c.validPublic(public) {
		return false
	}
	v := f.inverse(c.effectiveHash(hash))
	z1 := f.mul(signed.s, v)
	z2 := f.sub(zero, f.mul(signed.r, v))
	result := c.add(c.multiplyPublic(c.g, z1), c.multiplyPublic(public, z2))
	x, _ := c.toAffine(result)
	accept := (1 ^ result.atInfinity()) & equalWord(f.reduce(x), signed.r)
	return accept == 1
}
