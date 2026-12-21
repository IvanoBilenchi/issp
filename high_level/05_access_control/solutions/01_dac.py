# Implement a Discretionary Access Control (DAC) scheme.
#
# - Assume that all users are already authenticated.
# - The scheme should support the concept of file ownership.
# - The owner of a file implicitly has read and write permissions, and can grant
#   (and revoke) read and write access to other users.
# - Alice, Bob, and Carl are the owners of files "file_a.txt", "file_b.txt",
#   and "file_c.txt", respectively.
# - Make sure to implement fail-safe defaults.

from typing import Any

from issp import Actor, Channel, FileServer, Message, run_main

ASSIGNABLE_PERMISSIONS = {"read", "write"}  # Permissions that can be assigned

DEFAULT_ACL: dict[str, set[str]] = {}  # ACL of files with no explicit ACL: empty.
DEFAULT_PERMISSIONS: set[str] = set()  # Permissions of users not in a file's ACL: none.


class Server(FileServer):
    def __init__(self, channels: Channel | dict[str, Channel]) -> None:
        super().__init__(channels)
        self.add_handler("set_permissions", self.set_permissions)

        self.files = {
            "file_a.txt": "This file belongs to Alice.",
            "file_b.txt": "This file belongs to Bob.",
            "file_c.txt": "This file belongs to Carl.",
        }

        self.acls = {
            "file_a.txt": {"Alice": {"owner"}},
            "file_b.txt": {"Bob": {"owner"}},
            "file_c.txt": {"Carl": {"owner"}},
        }

    def authorize(self, sender: str, body: dict[str, Any]) -> bool:
        path, action = body["path"], body["action"]

        acl = self.acls.get(path, DEFAULT_ACL)  # Default to an empty ACL.
        permissions = acl.get(sender, DEFAULT_PERMISSIONS)  # Default to no permissions.

        # Owners are authorized to do anything with the file, including changing permissions.
        if "owner" in permissions:
            return True

        # Non-owners can only read or write if they have the corresponding permission.
        return action in permissions

    def set_permissions(self, sender: str, body: dict[str, Any]) -> dict[str, Any]:
        del sender  # Unused.
        acl = self.acls[body["path"]]
        current = acl.get(body["target"], DEFAULT_PERMISSIONS)
        requested = set(body["permissions"]) & ASSIGNABLE_PERMISSIONS  # Remove disallowed ones.

        # Only replace the assignable permissions, keeping the others (e.g. "owner") untouched.
        acl[body["target"]] = (current - ASSIGNABLE_PERMISSIONS) | requested
        return {"status": "success"}


def server(channel: Channel) -> None:
    Server(channel).listen()


def write_read_all(channel: Channel) -> None:
    files = ("file_a.txt", "file_b.txt", "file_c.txt")

    for path in files:
        msg = {"action": "write", "path": path, "data": f" Written by {channel.actor_name}."}
        channel.request(Message(to="Server", body=msg), quiet=True)

    for path in files:
        msg = {"action": "read", "path": path}
        channel.request(Message(to="Server", body=msg), quiet=True)


def alice(channel: Channel) -> None:
    write_read_all(channel)

    for path in ("file_a.txt", "file_b.txt", "file_c.txt"):
        msg = {
            "action": "set_permissions",
            "path": path,
            "target": "Bob",
            "permissions": ["write"],
        }
        channel.request(Message(to="Server", body=msg), quiet=True)

    for path in ("file_a.txt", "file_b.txt", "file_c.txt"):
        msg = {
            "action": "set_permissions",
            "path": path,
            "target": "Carl",
            "permissions": ["read"],
        }
        channel.request(Message(to="Server", body=msg), quiet=True)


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
