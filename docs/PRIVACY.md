# What goes online

Nothing unless you ask. The port does not start any connection of its own.

- **Version check, off by default.** The installer's "Check now" button and the portable zip's first run ask GitHub
  once, when you choose to, whether a newer release exists. With "Check for new versions" ticked, the launcher asks
  at most once a day. Each check is one anonymous request for this project's list of releases, with nothing about
  you, your computer or your game.
- **Updating, only when you say yes.** When a check finds a newer release, the launcher asks first. Only after a yes
  does it download that release's setup and its published checksum from this project's GitHub releases, check the
  file against the checksum, and start it for your install folder.
- **The game's update from Sony, only when you say yes.** When your update is missing or incomplete, the setup and
  the first-run console can download it for you. They show the files, sizes and servers first and ask. Only after a
  yes does the port read Sony's update list for your disc's title id (such as BCUS98116) from
  `a0.ww.np.dl.playstation.net` and download the 1.28 and 1.29 packages it names from `b0.ww.np.dl.playstation.net`,
  Sony's own servers. No other server is used. Your disc's title id is in the request; apart from what every web
  request carries, such as your IP address, nothing about you or your computer is sent. A second question asks
  before your own RPCS3 is started to install them. The packages stay in the install folder's `update-fetch` folder
  until you delete them (the setup asks after the install) or uninstall.

- **DSU motion, off by default.** With `dsu_port` set in `gameplay.ini`, the game talks to a DSU (cemuhook) motion
  server on 127.0.0.1 only, on your own computer; nothing leaves it.

- **Online settings, off by default.** The launcher's Online settings window writes `repsn.ini` or `community.ini`
  and contacts nothing while you type a server. Its **Find on LAN** button, only when you press it, sends one small
  broadcast to your own local network (UDP port 36100) and lists the compatible (re-psn) servers there that answer
  (servers started with `-discover`); nothing goes to the internet. With a compatible server chosen, the game may
  connect only to the address you entered, never to another server; this build does not open that connection yet,
  so nothing is sent. With a community server chosen, this build stays offline.

- **Project website** (`site/`): viewing it loads the Rajdhani font from Google Fonts, which sees your visit. The repository, installer and game do not.

Online multiplayer, if it comes, will only use a self-hosted server you choose.
