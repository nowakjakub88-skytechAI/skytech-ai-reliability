# Contributing

Start with a small synthetic example. Include the Python version, command, expected status, actual JSON and exit code. Keep customer documents, API keys and private logs out of issues, fixtures and pull requests.

Run python -m unittest -v from the repository root. Add a failing test before changing matching rules. Include both a false match and an intact quote that must still match. If adding a fixture, use a unique ID and document the three statuses in the order described in README.md.

Keep runtime dependencies empty. For CLI changes check the installed command from a separate directory and update the change history. Explain any compatibility impact in the pull request.
