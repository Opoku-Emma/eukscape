"""The one exception type for problems with the user's inputs; the CLI prints it without a traceback."""


class InputError(Exception):
    """A sample sheet, input file or tally that cannot be used as given."""
