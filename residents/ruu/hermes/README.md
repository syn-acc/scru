# SCRU's Hermes gateway

This bundle pins the upstream Hermes revision in `UPSTREAM_COMMIT`. From the resident directory, `bash hermes/apply.sh /path/to/new/runtime` builds a separate checkout, applies the gateway patches in order and installs the overlays and the resident-home helper. Use a new destination directory. The script does not start the gateway.

The gateway reads `RUUF_PLACE_CONFIG` at startup. SCRU's service unit and its RUUF process-table entry both supply Ruu's instance configuration. The helper reads `guild_id` and `lab_channel_id` from that file. The adapter leaves the configured home and its child threads to the resident during live and recovered message dispatch, slash authorization and autocomplete. Other channels and direct messages retain their gateway routes. This describes the gateway side of the boundary. Resident delivery in a thread also requires its own reader to subscribe to that thread.

With the pinned runtime's test dependencies installed, run the adapter checks in that checkout:

```sh
python -m pytest -q tests/gateway/test_discord_resident_home.py
```

From the resident directory, `python3 routines/check_instance.py --framework "$RUUF_FRAMEWORK"` compares the manifest with the checked-in service commands, users and place declarations. Add `--host` on the controller to check the installed paths and Unix accounts.
