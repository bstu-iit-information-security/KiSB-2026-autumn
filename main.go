package main

import (
	"errors"
	"fmt"
	"os"
)

const exampleMessage = "32313039383736353433323130393837" +
	"36353433323130393837363534333231" +
	"30393837363534333231303938373635" +
	"343332313039383736353433323130"

const exampleHash = "00557be5e584fd52a449b16b0251d05d27f94ab76cbaa6da890b59d8ef1e159d"

func rfc7091Vector() bool {
	c := newCurve(
		"8000000000000000000000000000000000000000000000000000000000000431",
		"0000000000000000000000000000000000000000000000000000000000000007",
		"5FBFF498AA938CE739B8E022FBAFEF40563F6E6A3472FC2A514C0CE9DAE23B7E",
		"8000000000000000000000000000000150FE8A1892976154C59CFC193ACCF5B3",
		"0000000000000000000000000000000000000000000000000000000000000002",
		"08E2A8A0E65147D4BD6316030E16D19C85C97F0A9CA267122B96ABBCEA7E8FC8",
	)
	d := hexConstant("7A929ADE789BB9BE10ED359DD39A72C11B60961F49397EEE1D19CE9891EC3B28")
	k := hexConstant("77105C9B20BCD3122823C8CF6FCC7B956DE33814E95B7FE64FED924594DCEAB3")
	hash := hexConstant("2DFBC1B372D89A1188C09C52E0EEC61FCE52032AB1022E8E67ECE6672B043EE5")
	expectedPublic := affine(
		hexConstant("7F2B49E270DB6D90D8595BEC458B50C58585BA1D4E9B788F6689DBD8E56FD80B"),
		hexConstant("26F1B489D6701DD185C8413A977B3CBBAF64D1C593D26627DFFB101A87FF77DA"),
	)
	expected := signature{
		hexConstant("41AA28D2F1AB148280CD9ED56FEDA41974053554A42767B83AD043FD39DC0493"),
		hexConstant("01456C64BA4642A1653C235A98A60249BCD6D3F746B631DF928014F6C5BF9C40"),
	}
	actual, err := c.publicKey(d)
	signed := c.signatureCandidate(d, c.effectiveHash(hash), k)
	return err == nil && c.equalPoints(actual, expectedPublic) == 1 &&
		signed == expected && c.verify(expectedPublic, hash, expected)
}

func printPublic(label string, c curve, p point) point {
	x, y := c.toAffine(p)
	fmt.Printf("%s.x = %s\n%s.y = %s\n", label, x.hex(), label, y.hex())
	return affine(x, y)
}

func demo(c curve) error {
	fmt.Println("ЛР №4, вариант 6. ГОСТ Р 34.10-2012, ECDH, сравнение точек")
	scaled := point{c.f.mul(c.g.x, uint256{4}), c.f.mul(c.g.y, uint256{8}), uint256{2}}
	equalScaled := c.equalPoints(c.g, scaled) == 1
	different := c.equalPoints(c.g, c.double(c.g)) == 0
	fmt.Printf("G и (4X, 8Y, 2Z): %t\n", equalScaled)
	fmt.Printf("G и 2G различаются: %t\n", different)
	if !equalScaled || !different || !rfc7091Vector() {
		return errors.New("не пройдены контрольные проверки")
	}
	fmt.Println("RFC 7091, раздел 7: Q, r, s и проверка подписи совпали.")

	fmt.Println("\nECDH, TC26 paramSetA")
	dAlice, err := randomScalar(c.scalars.modulus)
	if err != nil {
		return err
	}
	dBob, err := randomScalar(c.scalars.modulus)
	if err != nil {
		return err
	}
	publicAlice, err := c.publicKey(dAlice)
	if err != nil {
		return err
	}
	publicBob, err := c.publicKey(dBob)
	if err != nil {
		return err
	}
	alice := printPublic("QA", c, publicAlice)
	bob := printPublic("QB", c, publicBob)
	sharedA, err := c.sharedPoint(dAlice, bob)
	if err != nil {
		return err
	}
	sharedB, err := c.sharedPoint(dBob, alice)
	if err != nil {
		return err
	}
	xa, _ := c.toAffine(sharedA)
	xb, _ := c.toAffine(sharedB)
	same := c.equalPoints(sharedA, sharedB) == 1
	fmt.Printf("KA.x = %s\nKB.x = %s\nОбщий секрет совпал: %t\n", xa.hex(), xb.hex(), same)
	if !same {
		return errors.New("ECDH: общие точки различаются")
	}

	fmt.Println("\nЭЦП ГОСТ Р 34.10-2012, RFC 6986, сообщение M1")
	fmt.Printf("M1 (hex) =\n%s\n%s\n", exampleMessage[:64], exampleMessage[64:])
	fmt.Println("H(M1) = " + exampleHash)
	hash := hexConstant(exampleHash)
	signKey, err := randomScalar(c.scalars.modulus)
	if err != nil {
		return err
	}
	pubSign, err := c.publicKey(signKey)
	if err != nil {
		return err
	}
	pubSign = printPublic("Qsign", c, pubSign)
	signed, err := c.sign(signKey, hash)
	if err != nil {
		return err
	}
	fmt.Printf("r = %s\ns = %s\n", signed.r.hex(), signed.s.hex())
	verified := c.verify(pubSign, hash, signed)
	fmt.Printf("Исходная подпись принята: %t\n", verified)
	bad := signed
	raw := bad.s.bytes()
	raw[31] ^= 0x01
	bad.s = fromBytes(raw)
	badVerified := c.verify(pubSign, hash, bad)
	fmt.Printf("s после изменения последнего байта (XOR 01):\n%s\n", bad.s.hex())
	fmt.Printf("Искажённая подпись принята: %t\n", badVerified)
	if !verified || badVerified {
		return errors.New("неверный результат верификации")
	}
	return nil
}

func run(args []string) error {
	c := tc26Curve()
	if len(args) == 0 {
		return demo(c)
	}
	command := args[0]
	switch {
	case command == "public" && len(args) == 2,
		command == "ecdh" && len(args) == 4,
		command == "sign" && len(args) == 3,
		command == "verify" && len(args) == 6:
	default:
		return errors.New("команды: public d | ecdh d Qx Qy | sign d hash | verify Qx Qy hash r s")
	}
	var values [5]uint256
	for i, arg := range args[1:] {
		x, err := parseHex(arg)
		if err != nil {
			return fmt.Errorf("параметр %d: %w", i+1, err)
		}
		values[i] = x
	}
	switch command {
	case "public":
		public, err := c.publicKey(values[0])
		if err != nil {
			return err
		}
		printPublic("Q", c, public)
	case "ecdh":
		shared, err := c.sharedPoint(values[0], affine(values[1], values[2]))
		if err != nil {
			return err
		}
		x, _ := c.toAffine(shared)
		fmt.Println(x.hex())
	case "sign":
		signed, err := c.sign(values[0], values[1])
		if err != nil {
			return err
		}
		fmt.Printf("r = %s\ns = %s\n", signed.r.hex(), signed.s.hex())
	case "verify":
		fmt.Println(c.verify(affine(values[0], values[1]), values[2], signature{values[3], values[4]}))
	}
	return nil
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
