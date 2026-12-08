import sys
import json
from dataclasses import asdict

def main():
    import resource
    import ctypes
    import errno
    # Fail closed if Linux seccomp cannot be installed.
    lib = ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError('seccomp initialization failed')
    try:
        for name in (b'socket', b'connect', b'socketpair', b'io_uring_setup', b'io_uring_enter', b'io_uring_register'):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, nr, 0) != 0:
                raise RuntimeError('seccomp rule failed')
        if lib.seccomp_load(ctx) != 0:
            raise RuntimeError('seccomp load failed')
    finally:
        lib.seccomp_release(ctx)
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
    from app.services.documents import parse_document, MAX_BYTES
    # Preload parser modules before denying filesystem reads.
    import docx
    import pypdf
    import encodings.cp437
    import encodings.utf_8
    from docx import Document
    from io import BytesIO
    warmup = BytesIO()
    Document().save(warmup)
    Document(BytesIO(warmup.getvalue()))
    # Landlock restricts filesystem access after parser dependencies load.
    import os
    import platform
    if platform.machine() not in ("x86_64", "aarch64"):
        raise RuntimeError("Unsupported sandbox architecture")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    abi = libc.syscall(444, 0, 0, 1)
    if abi < 3:
        raise RuntimeError("Landlock ABI 3 required")
    class Ruleset(ctypes.Structure):
        _fields_ = [("handled_access_fs", ctypes.c_uint64)]
    rules = Ruleset((1 << 15) - 1)
    fd = libc.syscall(444, ctypes.byref(rules), ctypes.sizeof(rules), 0)
    if fd < 0:
        raise RuntimeError("Landlock ruleset failed")
    try:
        if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.syscall(446, fd, 0) != 0:
            raise RuntimeError("Landlock restriction failed")
    finally:
        os.close(fd)
    data=sys.stdin.buffer.read(MAX_BYTES+1)
    print(json.dumps([asdict(c) for c in parse_document(data,sys.argv[1])]))

if __name__=="__main__":
    main()
