# Contributing to ContradictIQ

Thanks for your interest in improving ContradictIQ.

## Before proposing a change

- Check existing issues or discussions first.
- Keep pull requests focused and explain the problem being solved.
- Do not claim a capability is implemented unless it exists in the source and can be verified.

## Development environment

Use Python 3.11 where possible:

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

The currently supplied source snapshot is incomplete: application imports refer to supporting modules that are not included. Restore the original project folders before attempting a full application run.

## Pull request checklist

- [ ] The change has a clear purpose.
- [ ] Tests are added or updated where possible.
- [ ] Tests have been run, or failures/limitations are clearly stated.
- [ ] Documentation reflects actual implemented behaviour.
- [ ] No credentials, private documents, local databases, model weights, or personal data are included.
- [ ] UI changes include screenshots where useful.

## Responsible reporting

When reporting a bug, include reproduction steps, expected and actual behaviour, Python version, operating system, and relevant logs. Remove private document content and personal paths before sharing.
