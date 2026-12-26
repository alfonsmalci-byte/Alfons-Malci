import os, socket, sys, unittest
class SocketDisabled(socket.socket):
    def __init__(self,*args,**kwargs):
        raise AssertionError("QA refuses sockets")
def deny(*args,**kwargs): raise AssertionError("QA refuses network")
socket.socket=SocketDisabled
socket.create_connection=socket.getaddrinfo=deny
suite=unittest.defaultTestLoader.discover(os.getcwd(),pattern="test*.py")
result=unittest.TextTestRunner(verbosity=0).run(suite)
print(f"OFFLINE_TOTAL={result.testsRun}")
sys.exit(not result.wasSuccessful())
