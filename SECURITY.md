# Security policy

## Reporting a problem privately

Please **do not open a public issue** for:

- security vulnerabilities, or
- critical bugs that could harm users' hardware or data (for example, anything that
  could overwrite the display's firmware or built-in theme).

Instead, use GitHub's private reporting: open the repository's **Security** tab and
click **Report a vulnerability**. Only the maintainer sees the report. This project does
not publish an email address.

Please include what you did, what happened, your `openheatsync detect` output, and the
version (`openheatsync --version`).

## Supported versions

Only the latest release receives fixes.

## Scope notes

openheatsync runs as a normal user, writes only to the display's serial port and reads
sensor values. The `.deb` package installs a udev rule that gives the logged-in user
access to that one device (USB `1a86:5722`).
