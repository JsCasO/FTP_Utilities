import os
import logging

from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

def main(user: str="Accord", passwd: str="accordslibrary", directory: str=".", permissions: str="elradfmwMT"):

    ftp_log_dir = os.path.join(os.path.expanduser("~"), "Documents", "workspace", "python", "ftp", "FTPLOGS")
    os.makedirs(ftp_log_dir, exist_ok=True)

    authorizer = DummyAuthorizer()
    authorizer.add_user(user, passwd, directory, permissions)
    
    handler = FTPHandler
    handler.authorizer = authorizer

    log_filename= os.path.join(ftp_log_dir, f"{user}slibrary.log")
    logging.basicConfig(filename=log_filename, level=logging.INFO)

    handler.banner = f"This is {user}'s library server -- READY"

    server = FTPServer(('127.0.0.1', 2121), handler)
    server.max_cons = 20
    server.max_cons_per_ip = 10

    server.serve_forever()
    


if __name__ == "__main__":
    main()
