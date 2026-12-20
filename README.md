# check_backup

A Nagios-compatible plugin that checks the age and result of a backup using a local status file. Requires Python 3.9+ on Linux or a compatible Unix system; no external Python packages.

## Installation

```sh
sudo install -m 755 check_backup /usr/local/lib/nagios/plugins/check_backup
```

## Usage

```sh
./check_backup d2 h2 x2 f/var/lib/backup/status/example
```

| Argument | Meaning |
| --- | --- |
| `d<days>`, `h<hours>`, `m<minutes>`, `s<seconds>` | Combined maximum backup age |
| `x<multiplier>` | Critical age multiplier (default: 1) |
| `f<filename>` | Local status file (required) |

Arguments can be supplied in any order. The example warns at 50 hours and becomes critical at 100 hours. With the default multiplier of 1, the check goes directly to CRITICAL at the age limit. Thresholds are inclusive.

The backup producer writes a status file containing two integers:

```text
<Unix timestamp in seconds> <backup exit code>
```

| Nagios status | Condition |
| --- | --- |
| OK (0) | Successful backup within the age limit |
| WARNING (1) | Successful backup at or above the warning limit |
| CRITICAL (2) | Failed backup, or age at or above the critical limit |
| UNKNOWN (3) | Missing, unreadable, malformed or oversized status file, future timestamp or invalid arguments |

The plugin also returns numeric age performance data when the timestamp is valid. It checks the reported backup result, not restore integrity.

## Upgrading from v1.0

Version 2 retains the local status-file interface and age arguments. The Bash implementation is replaced by Python, and SSH retrieval (the legacy `u` and `i` arguments) and shell evaluation are removed. Arrange local status-file delivery separately if needed.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## Credits and license

Originally written by **John E.P. Hynes** (HyTronix, 22 March 2015): [check_backup v1.0 on Nagios Exchange](https://exchange.nagios.org/directory/plugins/backup-and-recovery/others-backup-and-recovery/check_backup-28for-any-backup-system-29/details/).

Maintained by Stijn Jonker. John confirmed the BSD 2-Clause license and granted permission to publish the maintained version. Thanks, John!

Licensed under the [BSD 2-Clause License](LICENSE).

## Security

Run the plugin as an unprivileged monitoring account with read access to the status file. Only trusted backup producers should be able to write to the file or its parent directories and any symlink targets. Write status updates atomically. The plugin reads at most 4097 bytes, rejects files exceeding 4096 bytes and checks that the target is a regular file. It does not execute commands or change the file contents.

Report suspected vulnerabilities privately to the maintainer, rather than posting sensitive details in a public issue.
