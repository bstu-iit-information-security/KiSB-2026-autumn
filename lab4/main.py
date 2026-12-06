"""Тесты ECDH и ЭЦП ГОСТ Р 34.10-2012."""

import ec
import secure
import protocols as pr

# тестовая кривая из ГОСТ Р 34.10-2012 (256 бит)
CURVE = ec.Curve(
    p="8000000000000000000000000000000000000000000000000000000000000431",
    a="7",
    b="5FBFF498AA938CE739B8E022FBAFEF40563F6E6A3472FC2A514C0CE9DAE23B7E",
    gx="2",
    gy="08E2A8A0E65147D4BD6316030E16D19C85C97F0A9CA267122B96ABBCEA7E8FC8",
    q="8000000000000000000000000000000150FE8A1892976154C59CFC193ACCF5B3",
)
D = int("7A929ADE789BB9BE10ED359DD39A72C11B60961F49397EEE1D19CE9891EC3B28", 16)
E = int("2DFBC1B372D89A1188C09C52E0EEC61FCE52032AB1022E8E67ECE6672B043EE5", 16)
K = int("77105C9B20BCD3122823C8CF6FCC7B956DE33814E95B7FE64FED924594DCEAB3", 16)
EXP_QX = "7F2B49E270DB6D90D8595BEC458B50C58585BA1D4E9B788F6689DBD8E56FD80B"
EXP_QY = "26F1B489D6701DD185C8413A977B3CBBAF64D1C593D26627DFFB101A87FF77DA"
EXP_R = "41AA28D2F1AB148280CD9ED56FEDA41974053554A42767B83AD043FD39DC0493"
EXP_S = "01456C64BA4642A1653C235A98A60249BCD6D3F746B631DF928014F6C5BF9C40"

h = lambda v: format(v, "064X")


def show(title):
    print("\n== " + title + " ==")


def test_vector():
    show("1. Контрольный пример ГОСТ Р 34.10-2012")
    _, Q = pr.gen_keypair(CURVE, D)
    print("Qx:", h(Q.x))
    print("Qy:", h(Q.y))
    r, s = pr.sign(CURVE, D, Q, E, k=K)
    print("r :", h(r))
    print("s :", h(s))
    ok = (h(Q.x), h(Q.y), h(r), h(s)) == (EXP_QX, EXP_QY, EXP_R, EXP_S)
    print("Совпадает с эталоном:", ok)
    print("Проверка подписи:", pr.verify(CURVE, Q, E, r, s))


def test_ecdh():
    show("2. ECDH")
    dA, QA = pr.gen_keypair(CURVE)
    dB, QB = pr.gen_keypair(CURVE)
    print("QA.x:", h(QA.x))
    print("QB.x:", h(QB.x))
    ka, kb = pr.ecdh(CURVE, dA, QB), pr.ecdh(CURVE, dB, QA)
    print("Секрет Алисы:", h(ka))
    print("Секрет Боба :", h(kb))
    print("Совпадают:", ka == kb)


def test_sign_verify():
    show("3. Подпись и проверка, искажение s")
    d, Q = pr.gen_keypair(CURVE)
    msgs = [0x11, 0xABCDEF, E]
    for e in msgs:
        r, s = pr.sign(CURVE, d, Q, e)
        bad = s ^ 0xFF
        print("e=%s верна: %s, s с изменённым байтом: %s" % (
            format(e, "X")[:12], pr.verify(CURVE, Q, e, r, s), pr.verify(CURVE, Q, e, r, bad)))


def test_fault():
    show("4. Защита от Fault Injection")
    d, Q = pr.gen_keypair(CURVE)
    # сбой в открытом ключе
    Qbad = ec.Point(Q.x, Q.y ^ 1)
    # сбой, при котором ключ лежит на кривой, но Q != d*G
    Qother = ec.multiply(CURVE, d + 1, CURVE.G)
    # сбой при вычислении C = k*G
    flip = lambda R: ec.Point(R.x, R.y ^ (1 << 7))
    cases = [
        ("Q не на кривой", lambda: pr.sign(CURVE, d, Qbad, E)),
        ("Q на кривой, но Q != d*G", lambda: pr.sign(CURVE, d, Qother, E)),
        ("сбой при вычислении k*G", lambda: pr.sign(CURVE, d, Q, E, tamper=flip)),
    ]
    for name, f in cases:
        try:
            f()
            print(name + ": подпись выдана (ошибка защиты)")
        except secure.FaultError as ex:
            print(name + ": подпись отклонена (" + str(ex) + ")")


if __name__ == "__main__":
    test_vector()
    test_ecdh()
    test_sign_verify()
    test_fault()
