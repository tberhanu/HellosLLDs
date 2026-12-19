from locker_system import RandomKeyCodeGenerator


def test_code_has_six_digits_by_default():
    code = RandomKeyCodeGenerator().generate()

    assert len(code) == 6
    assert code.isdigit()


def test_code_length_is_configurable_and_constant():
    generator = RandomKeyCodeGenerator(length=4)

    # Many samples, so that a dropped leading zero would show up.
    assert {len(generator.generate()) for _ in range(500)} == {4}


def test_codes_vary():
    generator = RandomKeyCodeGenerator(length=12)

    assert len({generator.generate() for _ in range(20)}) > 1
