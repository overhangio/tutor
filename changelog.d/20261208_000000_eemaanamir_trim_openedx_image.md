- 💥[Improvement] Remove Node.js and `node_modules` from the production `openedx` image, which makes the image ~466 MB smaller (-18%, on top of the recent slimming landed in #1557 and #1580). Static assets are now built in a separate `assets` stage. The `openedx-dev` image still includes Node.js. (by @eemaanamir)

- Plugins that run `npm` in the `openedx-dockerfile` or `openedx-dockerfile-final` patches must move these commands to `openedx-dockerfile-pre-assets`. This patch now runs as root in the `assets` stage, and only the files under `/openedx` and `/mnt` are copied to the production image: system packages and `ENV` instructions added there are lost.

- When edx-platform is bind-mounted with `tutor local`, the initialization job no longer runs `npm` in the production image.
