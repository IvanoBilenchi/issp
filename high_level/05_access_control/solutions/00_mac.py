# Implement a Mandatory Access Control (MAC) scheme based on the Bell-LaPadula model.
#
# - Assume that all users are already authenticated.
# - Alice, Bob, and Carl have different security clearances: Bob has clearance
#   for confidential files, Carl for secret files, while Alice has no explicit clearance.
# - You must implement the ss-property and the *-property.
# - Make sure to implement fail-safe defaults.
#
# Hints:
# - Authorization decisions should be based on the "action" and "path" fields in the message body.
# - To avoid clutter, access control exercises only log activity from the server side.

from typing import Any

from issp import Actor, Channel, FileServer, Message, run_main

DEFAULT_LABEL: int = 2  # Label of files with no explicit label: Secret.
DEFAULT_CLEARANCE: int = 0  # Clearance of users with no explicit clearance: Unclassified.


class Server(FileServer):
    def __init__(self, channels: Channel | dict[str, Channel]) -> None:
        super().__init__(channels)

        self.files = {
            "public.txt": "This is a public file.",
            "confidential.txt": "This is a confidential file.",
            "secret.txt": "This is a secret file.",
        }

        self.labels = {
            "public.txt": 0,
            "confidential.txt": 1,
            "secret.txt": 2,
        }

        self.clearances = {
            "Bob": 1,
            "Carl": 2,
        }

    def authorize(self, sender: str, body: dict[str, Any]) -> bool:
        path, action = body["path"], body["action"]

        # Default values: lowest clearance and highest label.
        label = self.labels.get(path, DEFAULT_LABEL)
        clearance = self.clearances.get(sender, DEFAULT_CLEARANCE)

        if action == "read":
            # ss-property
            return label <= clearance

        if action == "write":
            # *-property
            return label >= clearance

        return False


def server(channel: Channel) -> None:
    Server(channel).listen()


def write_read_all(channel: Channel) -> None:
    files = ("public.txt", "confidential.txt", "secret.txt")

    for path in files:
        msg = {"action": "write", "path": path, "data": f" Written by {channel.actor_name}."}
        channel.request(Message(to="Server", body=msg), quiet=True)

    for path in files:
        msg = {"action": "read", "path": path}
        channel.request(Message(to="Server", body=msg), quiet=True)


def alice(channel: Channel) -> None:
    write_read_all(channel)


def bob(channel: Channel) -> None:
    write_read_all(channel)


def carl(channel: Channel) -> None:
    write_read_all(channel)


def main() -> None:
    Actor.start(
        Actor(server, priority=4),
        Actor(alice, priority=3),
        Actor(bob, priority=2),
        Actor(carl, priority=1),
    )


if __name__ == "__main__":
    run_main(main)
