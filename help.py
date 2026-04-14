#!/usr/bin/env python3
import os

README = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'README.md')


def main():
    with open(README) as f:
        print(f.read(), end='')


if __name__ == '__main__':
    main()
