# Linux Mint (Cinnamon) Chrome Remote Desktop 설치 및 `:0` 실시간 공유 매뉴얼

Linux Mint 22.x (Ubuntu 24.04 `noble` 기반) + Cinnamon 환경에서 **Chrome Remote Desktop**을 의존성 오류 없이 설치하고, 별도 가상 화면(`:20`)이 아닌 **현재 보고 있는 실제 모니터 화면(`DISPLAY=:0`)을 그대로 실시간 제어**하도록 구성하는 매뉴얼입니다.

---

## 1. 핵심 문제와 해결 요약

Linux Mint 22.x에서 최신 `chrome-remote-desktop`을 설치·실행할 때 자주 발생하는 3가지 문제를 아래 방식으로 해결합니다.

1. **`libxtst6 (>= 2:1.2.5)` 의존성 오류**
   - Ubuntu 24.04(`noble`)의 공식 `libxtst6` 버전은 `2:1.2.3-1.1ubuntu0.1`입니다(`libXtst.so.6` ABI는 동일).
   - `.deb` 내부 `DEBIAN/control`의 `libxtst6 (>= 2:1.2.5)`만 `2:1.2.3`으로 낮춰 리패키징한 뒤 `apt install`로 정상 설치하고 `apt-mark hold chrome-remote-desktop`으로 고정합니다.
2. **호스트가 계속 `오프라인`으로 표시되는 문제**
   - 원인 A: `/etc/X11/Xwrapper.config`가 `allowed_users=console`이면 백그라운드 서비스가 Xorg를 띄우지 못함 → `allowed_users=anybody`로 변경.
   - 원인 B: 가상 세션(`:20`)이 현재 Cinnamon(`:0`)과 같은 D-Bus를 공유하면 `cinnamon-session`이 즉시 종료됨 → `~/.chrome-remote-desktop-session`에 `dbus-run-session` 적용.
3. **현재 화면(`:0`)이 아니라 빈 새 화면(`:20`)이 보이는 문제**
   - `/opt/google/chrome-remote-desktop/shared_lib.py`의 `XDesktop.launch_session()`을 패치해 `:0` 소켓(`/tmp/.X11-unix/X0`)이 존재하면 새 Xorg/Cinnamon을 띄우지 않고 현재 화면(`DISPLAY=:0`)에 직접 연결합니다.

---

## 2. 애드온에서 간편 설정하기 (추천)

**시스템 설정 → 시나몬 애드온 → 원격 데스크톱** 메뉴에서 아래 순서로 진행할 수 있습니다.

1. **`CRD 설치 (Mint 호환)`** 클릭 → 공식 `.deb` 다운로드·`libxtst6` 호환 리패키징·`apt-mark hold`·그룹 추가·`Xwrapper` 설정을 한 번에 완료
2. **`현재 화면(:0) 실시간 공유 적용`** 클릭 → `shared_lib.py` 백업(`.orig`), `:0` 직결 패치, **부팅 후 로그인 대기 자동 재시도 및 키 반복 복구(`display0-restart.conf`)**까지 한 번에 적용
3. *(선택)* **부팅 직후 원격 접속 설정**에서 **`자동 로그인 + 잠금 켜기 (추천)`** 또는 **`자동 로그인만 켜기`** 선택 → PC 전원만 켜도 15초 내 원격 온라인 대기
4. **`원격 등록 페이지 열기 (Headless)`** 클릭 → Google 로그인 후 **시작 → 다음 → 승인** → `Debian Linux` 명령 복사
5. 터미널에 붙여넣고 6자리 PIN 설정 (또는 `--pin=원하는PIN` 추가)
6. 애드온에서 **`서비스 시작/재시작`** 클릭 후 `active` 상태 확인

---

## 3. 수동 명령어 절차 (터미널 직접 실행 시)

### 3-1. `.deb` 다운로드 및 `libxtst6` 호환 리패키징 설치

```bash
curl -fL -o /tmp/crd_orig.deb https://dl.google.com/linux/direct/chrome-remote-desktop_current_amd64.deb
rm -rf /tmp/crd-repack && mkdir -p /tmp/crd-repack
dpkg-deb -R /tmp/crd_orig.deb /tmp/crd-repack
sed -i 's/libxtst6 (>= 2:1\.2\.5)/libxtst6 (>= 2:1.2.3)/g' /tmp/crd-repack/DEBIAN/control
dpkg-deb -b /tmp/crd-repack /tmp/crd_mint22.deb

sudo apt-get update
sudo apt-get install -y /tmp/crd_mint22.deb
sudo apt-mark hold chrome-remote-desktop
sudo usermod -aG chrome-remote-desktop "$USER"
rm -rf /tmp/crd-repack /tmp/crd_orig.deb /tmp/crd_mint22.deb
```

### 3-2. `Xwrapper` 및 가상 세션 폴백 설정

```bash
# 백그라운드 서비스 Xorg 허용
sudo sed -i 's/^allowed_users=.*/allowed_users=anybody/' /etc/X11/Xwrapper.config

# 가상 세션(:20) 폴백용 독립 D-Bus 세션 스크립트
cat <<'EOF' > ~/.chrome-remote-desktop-session
unset DBUS_SESSION_BUS_ADDRESS
unset XDG_SESSION_ID
exec dbus-run-session -- /usr/bin/cinnamon-session-cinnamon2d
EOF
chmod 755 ~/.chrome-remote-desktop-session
```

### 3-3. 현재 모니터 화면(`:0`) 직접 실시간 공유 패치

`/opt/google/chrome-remote-desktop/shared_lib.py`를 원본 백업(`shared_lib.py.orig`)한 뒤 `XDesktop.launch_session()`을 수정합니다:

```python
  def launch_session(self, server_args, backoff_time):
    if os.path.exists(X_SOCKET_FILE_TEMPLATE % 0):
      logging.info("Attaching Chrome Remote Desktop directly to existing display :0.")
      self._setup_gnubby()
      self.child_env["DISPLAY"] = ":0"
      self.child_env["XAUTHORITY"] = os.path.expanduser("~/.Xauthority")
      self._wait_for_x()
      self.server_proc = subprocess.Popen(["sleep", "infinity"], env=self.child_env)
      self.session_proc = None
      self.server_inhibitor.record_started(MINIMUM_PROCESS_LIFETIME, backoff_time)
      return
    logging.info("Launching X server and X session.")
    super(XDesktop, self).launch_session(server_args, backoff_time)
```

> 원본 가상 세션(`:20`) 방식으로 되돌리려면 `sudo cp /opt/google/chrome-remote-desktop/shared_lib.py.orig /opt/google/chrome-remote-desktop/shared_lib.py` 후 서비스를 재시작하면 됩니다.

### 3-3-1. 재부팅 후 자동 재시도 및 키 반복(`Auto Repeat`) 복구 설정

부팅 직후 LightDM 로그인 화면 단계에서는 `~/.Xauthority`가 아직 갱신되지 않아 `:0` 연결이 일시 실패할 수 있으며, CRD가 `:0`에 붙을 때 X11 `Auto Repeat`(백스페이스 꾹 누르기 등)를 끌 수 있습니다. 아래 systemd drop-in을 추가하면 로그인 완료 후 10초 이내 자동 연결되고 키 반복도 자동 복구됩니다. CRD가 멈출 때 지우는 화면 설정(`DISPLAY`)도 `restore-display-env.sh`가 `:0`으로 되돌립니다. 부팅할 때는 `wait-for-display.sh`가 `:0`이 준비될 때까지 최대 80초 기다려, 가상 화면(`:20`)이 먼저 열리는 것을 막습니다.

```bash
sudo mkdir -p /etc/systemd/system/chrome-remote-desktop@.service.d
sudo cp /usr/share/cinammon-addon/scripts/crd-display0.conf \
  /etc/systemd/system/chrome-remote-desktop@.service.d/display0-restart.conf
sudo systemctl daemon-reload
```

### 3-3-2. 로그인 전(부팅 직후) 원격 접속 대기 구성 (선택)

PC 전원만 켜고 수동 로그인하지 않아도 외부에서 접속하려면 **LightDM 자동 로그인**과 **로그인 직후 자동 화면 잠금**을 함께 구성합니다. (시나몬 애드온 → **원격 데스크톱** 탭에서 원클릭 전환 가능)

```bash
# 1) LightDM 자동 로그인
sudo tee /etc/lightdm/lightdm.conf.d/80-cinammon-addon-autologin.conf > /dev/null <<EOF
[Seat:*]
autologin-user=${USER}
autologin-user-timeout=0
EOF

# 2) 로그인 2초 후 자동 화면 잠금 (물리 보안 유지)
mkdir -p ~/.config/autostart
cat <<'EOF' > ~/.config/autostart/cinammon-addon-lock-on-login.desktop
[Desktop Entry]
Type=Application
Name=Cinammon Addon - Lock Screen on Login
Exec=sh -c 'sleep 2 && cinnamon-screensaver-command -l'
X-GNOME-Autostart-enabled=true
NoDisplay=true
EOF
```

### 3-4. 호스트 등록 및 서비스 활성화

1. Chrome에서 https://remotedesktop.google.com/headless → **시작 → 다음 → 승인**
2. 표시된 `Debian Linux` 명령을 터미널에서 실행해 PIN 등록
3. 서비스 활성화 및 상태 확인:
   ```bash
   sudo systemctl enable --now "chrome-remote-desktop@${USER}.service"
   systemctl status "chrome-remote-desktop@${USER}.service" --no-pager
   ```

---

## 4. 트러블슈팅 체크리스트

- **온라인 여부 로그 확인**:
  ```bash
  journalctl -u "chrome-remote-desktop@${USER}.service" -n 30 --no-pager
  ```
  로그에 `Host ready to receive connections.`가 보이면 정상 온라인 상태입니다.
- **현재 연결된 DISPLAY 확인**:
  ```bash
  HOST_PID=$(pgrep -f chrome-remote-desktop-host | head -n 1)
  tr '\0' '\n' < /proc/$HOST_PID/environ | grep -E '^DISPLAY=|^XAUTHORITY='
  ```
  `DISPLAY=:0`이 출력되면 현재 실제 화면에 정상 연결된 상태입니다.
- **원격 데스크톱을 껐다 켠 뒤 터미널이 안 열릴 때**:
  ```bash
  /usr/share/cinammon-addon/scripts/restore-display-env.sh
  ```
- **패키지 업데이트를 다시 허용하고 싶을 때** (Ubuntu 26.04+ 등 `libxtst6 >= 2:1.2.5` 지원 환경으로 업그레이드 후):
  ```bash
  sudo apt-mark unhold chrome-remote-desktop
  ```
