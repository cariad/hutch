class BunnyError(Exception):
    """Raised when the bunny.net API fails or does something unexpected."""

    def __init__(self, template: str, *values: object) -> None:
        """
        Initialise the exception.

        Args:
            template: `%`-style description of what went wrong.
            values: Values to format into the template.
        """

        super().__init__(template % values if values else template)
