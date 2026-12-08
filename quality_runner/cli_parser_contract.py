"""The parser-registration surface consumed by command modules."""

from abc import abstractmethod
from argparse import ArgumentParser
from typing import Protocol


class CommandParsers(Protocol):
    @abstractmethod
    def add_parser(self, name: str, *, help: str) -> ArgumentParser:
        """Register a command using the concrete argument parser implementation."""
        raise NotImplementedError(f"No parser implementation for {name!r}: {help}")
