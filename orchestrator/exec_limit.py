"""POSIX subprocess resource limits, applied before exec (not a security sandbox)."""
import os
import resource
import sys


def main():
    cpu, memory, output = map(int, sys.argv[1:4])
    if min(cpu, memory, output) < 1 or len(sys.argv) < 5:
        raise ValueError('invalid resource limits or command')
    os.umask(0o077)
    for kind, limit in ((resource.RLIMIT_CPU, cpu), (resource.RLIMIT_AS, memory), (resource.RLIMIT_FSIZE, output)):
        old = resource.getrlimit(kind)[1]
        if old != resource.RLIM_INFINITY:
            limit = min(old, limit)
        resource.setrlimit(kind, (limit, limit))
    os.execvp(sys.argv[4], sys.argv[4:])


if __name__ == '__main__':
    main()
