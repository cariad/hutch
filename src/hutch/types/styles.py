from collections.abc import Callable, Mapping

type Styles = Mapping[str, Callable[[str], object]]
"""Functions that style template values, keyed by format specification."""
