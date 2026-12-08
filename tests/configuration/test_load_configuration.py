from json import dumps
from pathlib import Path

from pytest import mark, raises

from hutch.configuration import Configuration, load_configuration
from hutch.exceptions import ProblemFound
from hutch.printing import render
from hutch.problem_slug import ProblemSlug


@mark.parametrize(
    "content_type",
    [
        "font/t\x00tf",
        "font/ttf\r\n; charset=utf-8",
        "font/ttf; charset=utf-8\n",
        "font/ttf; charset=utf\x7f-8",
    ],
)
def test_load_configuration__content_type_control_characters(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_configuration` rejects a content type with control characters."""

    configuration_path.write_text(dumps({"content_types": {"ttf": content_type}}))

    with raises(ProblemFound) as ex:
        load_configuration(configuration_path)

    explanation = render(ex.value.problem.explanation)

    expected = "Content types must not contain control characters"

    assert expected in explanation


@mark.parametrize(
    "content_type",
    [
        "font/ttf;\tcharset=utf-8",
        "font/ttf\t; charset=utf-8",
    ],
)
def test_load_configuration__content_type_tabs(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_configuration` allows tabs around content type parameters."""

    configuration_path.write_text(dumps({"content_types": {"ttf": content_type}}))

    configuration = load_configuration(configuration_path)

    expected = Configuration(content_types={"ttf": content_type})
    assert configuration == expected


def test_load_configuration__content_types(configuration_path: Path) -> None:
    """Test that `load_configuration` loads content types."""

    configuration_path.write_text(
        '{"content_types": {"mjs": "text/javascript; charset=utf-8"}}',
    )

    configuration = load_configuration(configuration_path)

    expected = Configuration(
        content_types={
            "mjs": "text/javascript; charset=utf-8",
        },
    )

    assert configuration == expected


def test_load_configuration__directory(tmp_path: Path) -> None:
    """Test that `load_configuration` fails when the path can't be read as a file."""

    with raises(ProblemFound):
        load_configuration(tmp_path)


def test_load_configuration__empty_lists(configuration_path: Path) -> None:
    """Test that `load_configuration` loads empty lists as empty, not as omitted."""

    configuration_path.write_text('{"immutable": [], "mutable": []}')

    configuration = load_configuration(configuration_path)

    expected = Configuration(
        immutable=set(),
        mutable=set(),
    )

    assert configuration == expected


def test_load_configuration__empty_object(configuration_path: Path) -> None:
    """Test that `load_configuration` gives the default for an empty object."""

    configuration_path.write_text("{}")

    configuration = load_configuration(configuration_path)
    expected = Configuration()

    assert configuration == expected


def test_load_configuration__exactly_maximum_edge_rules(
    configuration_path: Path,
) -> None:
    """Test that `load_configuration` allows exactly the most edge rules."""

    configuration_path.write_text('{"maximum_edge_rules": 9}')

    configuration = load_configuration(configuration_path)
    expected = Configuration(maximum_edge_rules=9)

    assert configuration == expected


def test_load_configuration__extra_key(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file has an unknown key."""

    configuration_path.write_text('{"content_type": {}}')

    with raises(ProblemFound):
        load_configuration(configuration_path)


def test_load_configuration__found(
    build_directory: Path,
    home_directory: Path,
) -> None:
    """Test that `load_configuration` finds `~/.hutch.json` without a path."""

    (home_directory / ".hutch.json").write_text('{"maximum_edge_rules": 100}')

    configuration = load_configuration()
    expected = Configuration(maximum_edge_rules=100)

    assert configuration == expected


def test_load_configuration__immutable(configuration_path: Path) -> None:
    """Test that `load_configuration` loads the extensions of immutable files."""

    configuration_path.write_text('{"immutable": ["svg", "avif", "svg"]}')

    configuration = load_configuration(configuration_path)

    expected = Configuration(
        immutable={
            "avif",
            "svg",
        },
    )

    assert configuration == expected


@mark.parametrize(
    "extension",
    [
        "",
        "*.css",
        ".css",
        "CSS",
        "tar.gz",
    ],
)
def test_load_configuration__immutable_invalid_extension(
    configuration_path: Path,
    extension: str,
) -> None:
    """Test that `load_configuration` rejects an uppercase immutable extension."""

    configuration_path.write_text(dumps({"immutable": [extension]}))

    with raises(ProblemFound):
        load_configuration(configuration_path)


def test_load_configuration__immutable_not_list(configuration_path: Path) -> None:
    """Test that `load_configuration` rejects immutable extensions not in a list."""

    configuration_path.write_text('{"immutable": "css"}')

    with raises(ProblemFound):
        load_configuration(configuration_path)


@mark.parametrize(
    "content_type",
    [
        "",
        "f@nt/ttf",
        "font",
        "font /ttf",
        "font/",
        "font/(ttf)",
        "font/ttf/extra",
    ],
)
def test_load_configuration__invalid_content_type(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_configuration` fails when a content type isn't type/subtype."""

    configuration_path.write_text(
        f'{{"content_types": {{"ttf": "{content_type}"}}}}',
    )

    with raises(ProblemFound):
        load_configuration(configuration_path)


@mark.parametrize(
    "extension",
    [
        "",
        "*.ttf",
        ".ttf",
        "TTF",
        "tar.gz",
    ],
)
def test_load_configuration__invalid_extension(
    configuration_path: Path,
    extension: str,
) -> None:
    """Test that `load_configuration` fails when an extension isn't lowercase."""

    configuration_path.write_text(
        f'{{"content_types": {{"{extension}": "font/ttf"}}}}',
    )

    with raises(ProblemFound):
        load_configuration(configuration_path)


def test_load_configuration__invalid_json(configuration_path: Path) -> None:
    """Test that `load_configuration` raises a problem naming a file that isn't JSON."""

    configuration_path.write_text("{")

    with raises(ProblemFound) as ex:
        load_configuration(configuration_path)

    resolution = render(ex.value.problem.resolution)

    expected = (
        f"1. Fix {configuration_path}. See "
        "https://cariad.github.io/hutch/configuration/ for help.\n"
        "2. Run Hutch again."
    )

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
    assert resolution == expected


@mark.parametrize(
    "maximum_edge_rules",
    [
        "-1",
        "0",
        "1.5",
    ],
)
def test_load_configuration__maximum_edge_rules_invalid(
    configuration_path: Path,
    maximum_edge_rules: str,
) -> None:
    """Test that `load_configuration` rejects an invalid edge rule maximum."""

    configuration_path.write_text(f'{{"maximum_edge_rules": {maximum_edge_rules}}}')

    with raises(ProblemFound):
        load_configuration(configuration_path)


def test_load_configuration__maximum_edge_rules_loaded(
    configuration_path: Path,
) -> None:
    """Test that `load_configuration` loads the most edge rules a pull zone allows."""

    configuration_path.write_text('{"maximum_edge_rules": 100}')

    configuration = load_configuration(configuration_path)
    expected = Configuration(maximum_edge_rules=100)

    assert configuration == expected


def test_load_configuration__missing(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file it's given doesn't exist."""

    with raises(FileNotFoundError):
        load_configuration(configuration_path)


def test_load_configuration__missing_default(build_directory: Path) -> None:
    """Test that `load_configuration` gives defaults with no file to load."""

    configuration = load_configuration()
    expected = Configuration()

    assert configuration == expected


def test_load_configuration__mutable(configuration_path: Path) -> None:
    """Test that `load_configuration` loads the extensions of mutable files."""

    configuration_path.write_text('{"mutable": ["txt", "html", "txt"]}')

    configuration = load_configuration(configuration_path)

    expected = Configuration(
        mutable={
            "html",
            "txt",
        },
    )

    assert configuration == expected


def test_load_configuration__no_path(build_directory: Path) -> None:
    """Test that `load_configuration` loads `hutch.json` without a path."""

    Path("hutch.json").write_text('{"maximum_edge_rules": 100}')

    configuration = load_configuration()
    expected = Configuration(maximum_edge_rules=100)

    assert configuration == expected


def test_load_configuration__not_utf_8(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file isn't UTF-8."""

    configuration_path.write_text('{"content_types": {}}', encoding="utf-16")

    with raises(ProblemFound):
        load_configuration(configuration_path)


def test_load_configuration__too_many_edge_rules(configuration_path: Path) -> None:
    """Test that `load_configuration` raises the problem of too many edge rules."""

    configuration_path.write_text('{"maximum_edge_rules": 8}')

    with raises(ProblemFound) as ex:
        load_configuration(configuration_path)

    explanation = render(ex.value.problem.explanation)

    expected = "Hutch's configuration needs 9 edge rules, but a pull zone is allowed 8."

    assert ex.value.problem.slug is ProblemSlug.TOO_MANY_EDGE_RULES
    assert explanation == expected


def test_load_configuration__unreadable(
    unreadable_configuration_path: Path,
) -> None:
    """Test that `load_configuration` raises a problem when the file can't be read."""

    with raises(ProblemFound) as ex:
        load_configuration(unreadable_configuration_path)

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
