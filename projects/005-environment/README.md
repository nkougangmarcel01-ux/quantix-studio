# 005 — 3D production environment

**Objective:** a reproducible headless 3D pipeline on a laptop with no dedicated GPU and an unstable mobile connection.

## Context

| | |
|---|---|
| CPU | Intel i7-1165G7 — 4 cores / 8 threads |
| GPU | Intel Iris Xe, integrated, 2 GB shared |
| RAM | 16 GB |
| Connection | phone hotspot, throttled to 10–40 KB/s |
| OS | Windows 11, Smart App Control **enabled** |

The absence of a dedicated GPU rules out path-traced rendering: at 1080 × 1920, a single Cycles frame would take 10–30 s, i.e. 12–35 hours for a 66-second video. The decision was therefore **EEVEE** (real-time engine), which renders a frame in 1–3 s on this hardware.

## Blockers encountered, and how each was diagnosed

### 1. Smart App Control refuses unsigned binaries — silently

The portable Blender build would exit immediately with **no console output** and exit code `0xC0E90002`.

The program itself says nothing. The answer was in the operating system log:

```powershell
Get-WinEvent -LogName "Microsoft-Windows-CodeIntegrity/Operational"
```

Event 3077 named the blocked module: `cycles_kernel_oneapi_aot.dll`. Moving that file aside surfaced the next blocked module, then the process itself.

**Key finding:** Windows application control has **no per-application allow list**. It is either fully enabled or fully disabled, and disabling it cannot be undone without reinstalling the OS.

**Resolution:** install the Microsoft Store package, which is signed, instead of disabling a security feature. The unsigned portable build also started working afterwards, once the same version became a known application.

### 2. Downloads failing with DNS errors

Repeated `getaddrinfo failed` and TLS handshake timeouts, alongside a 311 ms latency. The network stack showed an active VPN tunnel adapter (`ProTUN`) as the default route.

Disabling the tunnel moved throughput from ~23 KB/s to ~135 KB/s immediately, and the failures stopped.

### 3. Resumable transfers

A 380 MB download over a link that drops every few minutes cannot be done in one request. The downloader therefore:

- resumes from the last received byte;
- verifies the **exact** expected byte count before extracting;
- gives up after a fixed number of consecutive stalls instead of looping forever.

One bug found and fixed here: the completion check compared against a rounded size (398 400 000) larger than the real file (398 351 060), so it could never succeed.

### 4. The Store installer failed twice with `0x80D03805`

A Delivery Optimization failure, not a packaging error. It returned after 450 MB and again after 140 MB. The working path was to let the Store's own installer run to completion.

### 5. The extension catalog would not sync

`blender --command extension sync` returned *“Online access required”* even after enabling network access in preferences, and then reported every package as missing.

**Resolution:** read the public catalog API directly, download the package archives, and install them locally:

```bash
blender -b --command extension install-file -r user_default <package>.zip
```

Two details matter: the server returns **403** without a `User-Agent` header, and legacy add-ons (packaged without a manifest) must be copied into `scripts/addons` and enabled explicitly.

## Installed result

| Component | Version | Licence |
|---|---|---|
| Blender | 4.5.17 LTS | GPL-3.0 |
| A.N.T. Landscape | 0.2.0 | GPL-2.0 |
| Atomic Blender PDB/XYZ | 1.9.1 | GPL-3.0 |
| BlenderKit | 3.21.8 | GPL-3.0 |
| Sketchfab plugin | 1.9.1 | Apache-2.0 |
| HDRI `studio_small_09` 2k | — | CC0 |

All extensions are enabled and persisted in the user preferences; the scene is reproducible from a Python script run with `blender -b -P`.

## Lessons

1. **A program that fails silently is an operating-system problem, not a program problem.** Check the system log before changing the program.
2. **Measure the network before blaming the server.** The bottleneck was a VPN tunnel, not the download host.
3. **Verify exact sizes.** A rounded constant in a completion check is a bug that only appears at 99 %.
4. **Prefer the signed package over disabling a security control.**
