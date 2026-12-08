from pathlib import Path

from hutch.caching import check_survey, survey_caching
from hutch.configuration import (
    CONFIGURATION_PATH,
    Configuration,
    find_configuration_file,
    load_configuration,
)
from hutch.exceptions import ProblemFound
from hutch.reporting import print_problem


class Hutch:
    """Manage bunny.net infrastructure for hosting static websites."""

    def __init__(self, config_file: Path | str | None = None) -> None:
        """
        Initialise the class.

        Args:
            config_file: Path to the configuration file, or leave empty to discover the
                nearest configuration. Hutch's defaults are used if no file is found.

        Raises:
            FileNotFoundError: The path was given, and the file doesn't exist.
            ProblemFound: The configuration file can't be used, or the configuration
                needs more edge rules than a pull zone is allowed. The problem is
                printed before this is raised.
        """

        path = find_configuration_file() if config_file is None else Path(config_file)

        self._config_file = path or CONFIGURATION_PATH
        """Path to the configuration file."""

        try:
            self._configuration = load_configuration(path)
            """Configuration."""

        except ProblemFound as ex:
            print_problem(ex.problem)
            raise

    def check_caching(self, directory: Path | str) -> None:
        """
        Check that every file in a directory is cached as intended.

        A file passes if its extension is immutable, so Hutch would cache it for a year,
        or mutable, so it's meant to be cached for five minutes. Files with no extension
        pass too.

        Nothing is printed when the check passes. When it doesn't, every extension found
        is listed as immutable or cached for five minutes, then the problem is printed.

        Args:
            directory: Directory to check, such as a website's build directory.

        Raises:
            CachingNotAccountedFor: Files have extensions that the configuration doesn't
                account for.
            OSError: A directory couldn't be read, so its files couldn't be found, or a
                file couldn't be checked.
        """

        directory = Path(directory)
        survey = survey_caching(directory, self._configuration)

        check_survey(
            survey,
            directory,
            self._config_file,
        )

    @property
    def config_file(self) -> Path:
        """
        Path to the configuration file.

        If no path was given and no configuration file was found, this is `hutch.json`
        in the working directory, which doesn't exist.
        """

        return self._config_file

    @property
    def configuration(self) -> Configuration:
        """Configuration that was loaded from the configuration file."""

        return self._configuration
