import subprocess, glob


class Host:

    def execute(self, *arguments: str) -> list[str]:
        args: list[str] = list(arguments)
        return self._execute_internal(args)

    def _execute_internal(self, args: list[str]) -> list[str]:
        try:
            args = self._normalize_path_arguments(args)
            print(f"Executing: {args=}")
            res = subprocess.run(args, text=True, capture_output=True, check=False)

            if res.returncode != 0:
                print(f"Failed to execute command {args}. Error: {res.stderr}")
                return []

            res_lines = res.stdout.splitlines()
            print(f"{res_lines=}")
            return res_lines
        except subprocess.CalledProcessError as ex:
            print(f"Failed to execute command. Exception: {str(ex)}")
            return []

    def _normalize_path_arguments(self, args: list[str]) -> list[str]:
        n_args = []

        for arg in args:
            if glob.has_magic(arg):
                print(f"Normalizing arg {arg} -  path with magic: {glob.glob(arg)=}")
                n_args.extend(glob.glob(arg))
            else:
                n_args.append(arg)
        return n_args


class RemoteSSHHost(Host):
    _user: str
    _server: str
    _ssh: str = "ssh"

    def __init__(self, user: str, server: str) -> None:
        super().__init__()
        self._user = user
        self._server = server

    def execute(self, *arguments: str) -> list[str]:
        ssh_cmd = (self._ssh, f"{self._user}@{self._server}")
        args = ssh_cmd + arguments
        return super().execute(*args)
