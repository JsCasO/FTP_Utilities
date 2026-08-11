import os
import re
import json
import argparse

from ftplib import FTP, all_errors
from pathlib import Path
from operator import itemgetter
from contextlib import contextmanager

candidates = []
pattern = re.compile(r'^([a-zA-Z0-9]+_){1,6}\d{2}\.pdf$')

def ftp_recursive_mlsd_directories(ftp, target_directory):
    ftp.cwd(target_directory)
    current_dir = ftp.mlsd()
    
    for name, facts in current_dir:
        if name in '.' '..':
            continue
        
        path = os.path.join(target_directory, name)

        if facts.get('type') == 'dir':
            ftp_recursive_mlsd_directories(ftp, path)
        else:
            result = pattern.match(name)
            if result:
                candidates.append(dict(name=name, remote_path=f"{os.path.join(target_directory, name)}"))


def normalize_posix_path(base_path: str) -> str:
    if base_path.startswith("/"):
        return base_path
    else:
       normalized_posix_path = os.path.join("/", base_path) 
       return normalized_posix_path

def write_properties_file(file_path: str, data: dict):
    properties_file = os.path.join(file_path, "ftp_latest.properties")

    try:
        with open(properties_file, "w", encoding="utf-8") as file:
            for key, value in data.items():
                file.write(f"{key}: {value}\n")
        print("Properties file written")

    except OSError as e:
        raise RuntimeError(f"Unexpected error trying to write properties file: {e}") from e
        

def get_latest_candidate() -> dict:
    sorted_candidates = sorted(candidates, reverse=True, key=itemgetter('name'))
    latest_candidate = sorted_candidates[0]
    return latest_candidate

def retrieve_latest_file(ftp: FTP, remote_file_path: str, download_dir: str='.'):
    filename = Path(remote_file_path).name

    local_directory = Path(download_dir).resolve()

    local_path = local_directory / filename

    try:
        fd = os.open(local_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with open(fd, 'wb') as file:
            ftp.retrbinary(f"RETR {remote_file_path}", file.write, blocksize=8192)
            print(f"File downloaded to: {local_path}")

    except all_errors as ftp_err:
        print(f"FTP or Network failure occur: {ftp_err}")
    except Exception as e:
        print(f"Local OS failure exception: {e}")


@contextmanager
def establish_ftp_connection(host: str, port: int, user: str, password: str, timeout: int):
    try:
        with FTP() as ftp:
            ftp.connect(host, port, timeout)
            ftp.login(user=user, passwd=password)

            yield ftp
        
    except OSError as e:
        raise RuntimeError(f"Failed to establish ftp connection to {host}") from e

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Python FTP Command line to connect to ftp share library to get latest version available"
    )
    parser.add_argument(
        "--host",
        type=str,
        help="FTP ip server host to connect to",
        required=True
    )
    parser.add_argument(
        "--port",
        type=int,
        help="FTP port server use to connect to",
        required=True
    )
    parser.add_argument(
        "--user",
        type=str,
        help="User to use in ftp connection",
        required=True
    )
    parser.add_argument(
        '--password',
        type=str,
        help="Password for provided user",
        required=True
    )   
    parser.add_argument(
        '--base-path',
        type=str,
        help="Base path inside ftp server to move into",
        required=True
    )   
    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        help="FTP connection timeout",
        required=False
    )
    parser.add_argument(
        '--properties-file-path',
        type=str,
        default='.',
        help="Path where properties file containing script result is going to be created",
        required=False
    )
    parser.add_argument(
        '--retrieve-file',
        type=bool,
        default=False,
        help="Flag to retrieve latest file from server not only write properties file",
        required=False
    )

    return parser.parse_args()


def main():  

    args = parse_arguments()
    ftp_path = normalize_posix_path(args.base_path)

    with establish_ftp_connection(args.host, args.port, args.user, args.password, args.timeout) as ftp: 
        ftp_recursive_mlsd_directories(ftp, ftp_path) 
 
    latest_candidate = get_latest_candidate()
    write_properties_file(args.properties_file_path, latest_candidate)

    if args.retrieve_file :
        with establish_ftp_connection(args.host, args.port, args.user, args.password, args.timeout) as ftp: 
            retrieve_latest_file(ftp, latest_candidate['remote_path'])

if __name__ == "__main__":
    main()
