# Windows socket root cause

Reproduced in isolated child processes using Python 3.11.9 on Windows-10-10.0.26300-SP0. Policy: WindowsProactorEventLoopPolicy; loop: ProactorEventLoop.

Both direct asyncio initialization and LanceDB import hit the old hook. Socket family AF_INET (2), type SOCK_STREAM (1); denied event socket.connect. The reproduced targets were 127.0.0.1:49955 for asyncio and 127.0.0.1:49956 for LanceDB. These were freshly created ephemeral listeners in Python's socketpair implementation, not provider endpoints. Full stacks: reproduction_asyncio.txt and reproduction_lancedb.txt.

Call chain: LanceDB background_loop -> asyncio.new_event_loop -> ProactorEventLoop -> _make_self_pipe -> socket.socketpair -> client.connect(listener address) -> old audit denial. The interrupted loop constructor also caused a secondary destructor AttributeError.

Fix: capture the actual socketpair and BaseProactorEventLoop._make_self_pipe code objects. Permit bind/connect only when their immediate call frames match, the socket is the exact pair implementation's listener/client object, family/type are AF_INET/SOCK_STREAM, binding is 127.0.0.1 port zero, and connection targets that exact currently listening socket's assigned endpoint. Direct socketpair use and arbitrary localhost remain blocked.

This fix passed the real asyncio/temporary LanceDB startup test. The later production preflight found a separate filesystem-boundary incompatibility, described in production_store_integrity.md.
