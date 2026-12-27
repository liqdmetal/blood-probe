"""Generate a deterministic HTML escaping differential against Python's stdlib."""
import html
import json
import random


def cases():
    yield ""
    for char in "&<>\"'":
        for width in (1, 16, 32, 64, 128):
            for offset in (width - 1, width, width + 1):
                yield "a" * offset + char + "b" * (width + 1 - offset)
    rng = random.Random(31)
    for size in range(1, 130):
        yield "".join(rng.choice("ABC xyz09&<>\"'\\\n\té界🦀") for _ in range(size))


def literal(text):
    return json.dumps(text, ensure_ascii=False)


if __name__ == "__main__":
    print('namespace html')
    print('test "HTML text and quoted attributes agree with Python html.escape" {')
    print('    for (source, expected) in [')
    for source in cases():
        # Blood spells the same apostrophe reference in decimal.
        expected = html.escape(source, quote=True).replace("&#x27;", "&#39;")
        print(f'        ({literal(source)}, {literal(expected)}),')
    print('''    ] {
        assert escape_text(source) == expected
        assert escape_attr(source) == expected
    }
}''')
