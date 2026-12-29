# The stages after 2.3.0

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md`, The versions. Each stage is a design: what the application is at its end, what changes in which
files, what proves it.

## V3.0.0 — it makes its next version

**P38 · its own next version.** An instance works on a copy of the application and hands over a version that passed; a person says
yes; the program that starts the instance takes it up, and goes back by itself when it does not stand.

*Two places, and nothing between them but a folder.* The copy runs in a container of its own, made of the same image, started on
the person's machine by `deploy/build.sh next`. No container starts another, since what can start one holds the machine. The copy
has its own volumes, its own name and port, a provider's key with a limit of its own where the provider gives one, and no login, no
tome and none of the first one's records. It is shown the first's application to read only, and has one folder it writes for the
first: `/handed`.

*What the copy does.* The application is folded through its own app rung (P31), so its wizards are whole there, and stands as a
repository whose first commit is the version in use. The lead there is given one task, a person's words or a fault of the board's.
It works as any agent does, and what it did is the difference between the two commits.

*The gate* is a program the copy cannot change, `deploy/gate.sh`, shown to read only from the first's own version: it takes the new
version out of the commit into an empty folder, and runs that version's tests and also the tests of the version in use, those a
task names as to be changed aside; it builds the page; it starts the new version on an empty instance and on a copy of an instance the version in
use laid out, and tries both as `build.sh test` does. A test of the version in use taken away or changed is named to the person by
its name. What passed is laid in `/handed/<version>/` with the difference, the gate's log and its checksum.

*The person* sees it in the first instance as every change of others is seen (P35): the difference, what the gate said, which tests
are others now. Kept, it is copied beside the version in use, never over it. Nothing is taken up without that yes, and it is a
yes to that checksum.

*Taking it up.* `/versions/<version>/` stand side by side on a volume, and one file names the one in use. The entry point starts it
and waits for its health and one page; where neither comes within two minutes it writes down why, names the earlier one again and
starts that. The instance's records are copied before a new version first opens them, so the earlier one finds them as it left them.
The last three versions are kept.

*What stands before it.* The gate has to have held for a version made by hand: 2.2.0's own commit put through it, and the same
commit with one fault put in for each part of the gate, each caught by that part. Until then no version makes the next.

*Files.* `deploy/build.sh` (`next`, `handed`), `deploy/gate.sh`, `deploy/entrypoint.sh`, `deploy/docker-compose.yml`;
`server/versions.py` for what was handed over and the yes; a window of it on the page's strip of changes.

*What proves it.* Without Docker: the gate on a made-up application with each fault, the taking up and the going back as programs
on folders. With it: one small fault of the board's mended by the copy, from the task to the instance running the new version, and
a version that does not start, from which the instance comes back by itself.
