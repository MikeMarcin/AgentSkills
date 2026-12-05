# Roblox delivery

A gameplay cue, a retained recording, the heard delivery and a Roblox asset ID
are separate identities. An approved recording and an approved experience upload
are separate decisions.

## Import profile

The custom audio import profile was checked on 2026-11-28: one audio track in
MP3, OGG, WAV or FLAC, at most 48 kHz, mono, stereo, 3.0 or 5.1, under
20,000,000 bytes and under 420 seconds. A receipt with `"platform": "roblox"`
fails `verify` outside it. Use mono for most positioned one-shots and stereo for
a music bed. Avoid bulk import. Dashboard, Studio and Open Cloud imports have
distinct workflows and route-specific limits; prefer an attended owner-context
Studio or Dashboard import. Studio transcodes imports, so an offline digest
verifies the upload input, not the stream Roblox serves.
[Audio assets](https://create.roblox.com/docs/audio/assets) ·
[Open Cloud asset types](https://create.roblox.com/docs/cloud/guides/usage-assets)

## Rights on the platform

The uploader needs the legal right to provide the audio under Roblox's terms.
A Creator Store asset may carry in-experience usage permission without any right
to extract or redistribute its bytes: treat its ID as a separately authorized
platform reference, never as a retained library source.
[Roblox Terms of Use](https://en.help.roblox.com/hc/en-us/articles/115004647846-Roblox-Terms-of-Use)

## Import and binding

Before any upload, verify the experience's actual owner and universe, the user or
group creator, and the operator's authority over that owner's development items.
For a group-owned experience, create the asset as the group. A repository or
organization name does not prove Roblox ownership. An upload, a permission grant
and a publication each need their own authorization.
[Group roles](https://create.roblox.com/docs/projects/groups)

Bind a cue to an asset ID only when moderation has completed, the intended
experience can use the asset and a non-owner client hears it in game. If an
owner-only Studio test works and a collaborator is silent, inspect Output and the
asset's game permissions. An explicit game grant uses the universe ID and is
permanent, so review the target first.
[Asset permissions](https://create.roblox.com/docs/projects/assets/privacy)

The binding records the cue and selection version, delivery digest, asset ID,
a nonpersonal experience alias, the verified creator context, moderation state
and the dated in-experience playback result. Precise owner and account details
stay in the operator's restricted receipt. Runtime code reads a small cue-to-ID
mapping with no filesystem lookup during play. A restricted ID, pending
moderation or failed load leaves the cue unbound and the action playable with its
visual feedback.
