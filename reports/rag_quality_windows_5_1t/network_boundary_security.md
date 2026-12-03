# Network boundary security

No repair or policy relaxation. The existing hook rejects socket.connect and socket.getaddrinfo without distinguishing asyncio internal signaling. The signed workflow is unchanged.

Negative security tests were not run in this task. External UDP, alternative provider modules, arbitrary loopback and native-library network isolation are not newly certified. The Python hook is not an OS firewall.

The consumed receipt was preserved. A future task must establish the legitimate new-run procedure and narrowly distinguish internal runtime signaling before executing the requested regression matrix.
