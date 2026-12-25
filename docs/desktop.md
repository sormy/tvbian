# The desktop

A light desktop for the box: windows, a dock, a browser, a file manager and a film player.

## Install

As root on the box, with 2 GB free (`df -h /` shows it) and about 460 MB to download:

```sh
apt update
apt install --install-recommends tvb-desktop
systemctl enable --now greetd
```

- `--install-recommends` brings the programs. Without it the desktop comes up with no browser, file
  manager, player or terminal.
- On a box without an everyday user it asks for a name and a password: the account to log in with.
  An account you made before needs the groups `video`, `render`, `audio` and `input`:
  [First login](first-login.md).
- The last line starts the login screen now and at each boot. `systemctl disable --now greetd` goes
  back to the console.

## Log in

The login screen comes up on the TV. Enter the name and the password with a keyboard. The screen
locks after 15 minutes without input; the same password opens it.

## Find your way

| To                          | Do                                                   |
| --------------------------- | ---------------------------------------------------- |
| open the browser            | click it in the dock, at the bottom                  |
| see your files              | click the file manager in the dock                   |
| open any other program      | click **TVBian**, at the top left, and type its name |
| log out, restart, shut down | right-click the desktop                              |
| set the screen or the sound | click its icon at the top right                      |
| switch light and dark       | click **◐** at the top right                         |

## Watch a film

Copy it from another computer into your home folder, then double-click it in the file manager:

```sh
scp film.mkv <user>@<hostname>.local:
```

`f` switches to full screen and back, space pauses, `q` closes.

## Add or remove a program

Any Debian program, as root:

```sh
apt install vlc
apt remove vlc
```

The desktop's own programs are removed the same way, each alone: the desktop stays. `apt autoremove`
then frees what only that program used.
