# Reproduction guide

**CPU model:** 13th Gen Intel(R) Core(TM) i9-13900K

**OS and kernel version:** Linux linux-MS-7D91 7.0.0-43-generic #43~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC Sat Oct 31 06:52:47 UTC 2024 x86_64 GNU/Linux

**Project root:** `~/sss-a2`

---

## 1. Capture the environment baseline

```bash
cd ~/sss-a2
lscpu > setup/lscpu.txt
uname -a > setup/kernel.txt
# logical CPU map; P-cores 0-15 (SMT), E-cores 16-31
lscpu -e > setup/pcore_ecore.txt
```

---

## 2. Install build dependencies

```bash
# To build Mastik
sudo apt install -y binutils-dev libelf-dev libdwarf-dev
# To build GnuPG
sudo apt install -y gcc-12
```

---

## 3. Build the Mastik toolkit

```bash
cd ~/sss-a2/Mastik
./configure
make
# no need to install
```

---

## 4. Pin the CPU clock

```bash
sudo cpupower frequency-set -g performance
echo 1 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo   # stop turbo drift
```

---

## 5. Calibrate the threshold

```bash
cd ~/sss-a2/Mastik/demo
# SMT siblings(same core)
taskset -c 4,5 ./FR-threshold
# cross core
taskset -c 4,6 ./FR-threshold
# E-cores, same cluster (shared L2)
taskset -c 20,23 ./FR-threshold
# E-cores, different clusters (shared L3)
taskset -c 20,24 ./FR-threshold
```

---

## 6. Prime+Probe AES

```bash
cd ~/sss-a2/Mastik/demo
make ST-L1PP-AES
mkdir -p ~/sss-a2/results
taskset -c 2 ./ST-L1PP-AES -a -h | tee ~/sss-a2/results/aes-l1pp.txt
```

```bash
cd ~/sss-a2
# P-core -> results/core2.csv  + results/core2.png
python3 experiment_script/l1pp_samples_bench.py 2
# E-core -> results/core20.csv + results/core20.png
python3 experiment_script/l1pp_samples_bench.py 20
```

---

## 7. Flush+Reload file-access demo

```bash
cd ~/sss-a2/Mastik/demo
# attacker
taskset -c 4 ./FR-2-file-access
```
On a new shell:

```bash
cd ~/sss-a2/Mastik/demo
# same core
taskset -c 5 ./FR-2-victim
# cross core
taskset -c 6 ./FR-2-victim
```

---

## 8. Flush+Reload on RSA

### 8a. Build GnuPG 1.4.13

```bash
cd ~/sss-a2/src
wget -c https://gnupg.org/ftp/gcrypt/gnupg/gnupg-1.4.13.tar.bz2
tar xjf gnupg-1.4.13.tar.bz2
cd gnupg-1.4.13
./configure CC=gcc-12 CFLAGS="-g -O2 -fcommon" --prefix=$HOME/sss-a2/gpg-1.4.13
make MAKEINFO=true 2>&1 | tee ~/sss-a2/src/gnupg-build.log
make MAKEINFO=true install
```
### 8b. Generate the victim RSA key

Params in `setup/victim-key.params`: 2048-bit RSA, sign-only, no passphrase (so the signing
loop never blocks).

```bash
export GNUPGHOME=~/sss-a2/victim-gnupg
mkdir -p "$GNUPGHOME" && chmod 700 "$GNUPGHOME"
~/sss-a2/gpg-1.4.13/bin/gpg --batch --gen-key ~/sss-a2/setup/victim-key.params
```

### 8c. Run the attack

```bash
cd ~/sss-a2/Mastik/demo
make FR-gnupg-1.4.13
export GNUPGHOME=~/sss-a2/victim-gnupg
taskset -c 6 bash -c 'while true; do ~/sss-a2/gpg-1.4.13/bin/gpg --yes -b echo.c; done' &
sleep 1
taskset -c 4 ./FR-gnupg-1.4.13 ~/sss-a2/gpg-1.4.13/bin/gpg > ~/sss-a2/results/fr-trace.txt
kill %1
```
### 8d. Count the operations

```bash
cd ~/sss-a2
python3 experiment_script/rsa_op_stats.py results/fr-trace.txt
```

---

## 9. GnuPG 1.4.14

### 9a. Build

```bash
cd ~/sss-a2/src
wget -c https://gnupg.org/ftp/gcrypt/gnupg/gnupg-1.4.14.tar.bz2
tar xjf gnupg-1.4.14.tar.bz2
cd gnupg-1.4.14
./configure CC=gcc-12 CFLAGS="-g -O2 -fcommon" --prefix=$HOME/sss-a2/gpg-1.4.14
make MAKEINFO=true 2>&1 | tee ~/sss-a2/src/gnupg-1.4.14-build.log
make MAKEINFO=true install
```

### 9b. Run the attack against 1.4.14 and count the operations

```bash
cd ~/sss-a2/Mastik/demo
export GNUPGHOME=~/sss-a2/victim-gnupg
taskset -c 6 bash -c 'while true; do ~/sss-a2/gpg-1.4.14/bin/gpg --yes -b echo.c; done' &
sleep 1
taskset -c 4 ./FR-gnupg-1.4.13 ~/sss-a2/gpg-1.4.14/bin/gpg > ~/sss-a2/results/fr-trace-1.4.14.txt
kill %1
cd ~/sss-a2
python3 experiment_script/rsa_op_stats.py results/fr-trace-1.4.14.txt
# 1.4.13, for comparison
python3 experiment_script/rsa_op_stats.py results/fr-trace.txt
```
