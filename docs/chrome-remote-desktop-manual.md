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

## 2. 애드온에서 순서대로 설정하기 (추천)

**시스템 설정 → 시나몬 애드온 → 원격 데스크톱**에서 1단계부터 5단계까지 차례로 누릅니다. 앞 단계가 끝나야 다음 단계 버튼이 켜지고, 끝난 단계는 **완료**로 표시됩니다.

### 1단계  설치

**[설치]**를 누르고 관리자 암호를 입력합니다. 설치 파일은 자동으로 받으며, 민트에서 생기는 `libxtst6` 오류도 함께 해결합니다.

### 2단계  현재 화면 공유

**[적용]**을 누릅니다. 지금 보고 있는 화면을 그대로 공유합니다. 등록보다 먼저 적용해야 별도의 가상 화면이 생기지 않습니다.

### 3단계  구글 계정 등록

1. **[등록 페이지 열기]**를 누릅니다.
2. 접속할 때 쓸 구글 계정인지 확인하고 **시작 → 다음 → 승인**을 누릅니다. 페이지에서 `.deb` 파일은 받지 않습니다.
3. **Debian Linux** 명령을 복사합니다.
4. 애드온으로 돌아와 **[터미널 열기]**를 누릅니다.
5. `Ctrl+Shift+V`로 붙여넣고 `Enter`를 누릅니다.
6. 6자리 이상의 PIN을 두 번 입력합니다. 입력하는 숫자는 화면에 보이지 않습니다.

등록이 끝나면 애드온에 등록된 구글 계정이 표시됩니다.

> 등록 명령에는 인증 코드가 들어 있습니다. 다른 사람에게 보내지 마세요. 애드온은 이 명령을 저장하지 않고, 3단계에서 여는 터미널도 명령 기록을 남기지 않습니다.

### 4단계  원격 서비스 켜기

**[켜기]**를 누릅니다. PC를 켤 때마다 자동으로 시작합니다. 3단계에서 이미 켜졌다면 자동으로 **완료**가 됩니다.

### 5단계  다른 기기에서 접속

1. 휴대폰이나 다른 PC에서 https://remotedesktop.google.com/access 를 열거나 Chrome 원격 데스크톱 앱을 켭니다.
2. **3단계에서 등록한 것과 같은 구글 계정**으로 로그인합니다.
3. 목록에서 이 PC를 누르고 PIN을 입력합니다.

### 추가 설정 (선택)

- **부팅하면 자동 로그인**: PC를 켜기만 해도 원격 접속이 됩니다. 켜면 화면 잠금도 함께 켜집니다.
- **로그인 직후 화면 잠금**: 자동 로그인한 뒤 바로 화면을 잠급니다.
- **원격 서비스 재시작 / 중지**: 접속이 안 될 때 다시 시작하거나 잠시 멈춥니다.
- **가상 화면으로 되돌리기**: 별도의 새 화면을 쓰는 원래 방식으로 되돌립니다.
- **제거**: 원격 서비스를 끄고 프로그램을 삭제합니다.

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

PC 전원만 켜고 수동 로그인하지 않아도 외부에서 접속하려면 **LightDM 자동 로그인**과 **로그인 직후 자동 화면 잠금**을 함께 구성합니다. (시나몬 애드온 → **원격 데스크톱** → **추가 설정**에서도 켤 수 있음)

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

- **서비스가 켜자마자 "중지됨"으로 바뀔 때**: 구글 계정 등록이 안 된 상태입니다. 3단계를 먼저 마치세요.
- **등록 페이지에서 받은 `.deb` 설치 중 `libxtst6` 오류가 날 때**: 그 파일은 필요 없습니다. 1단계의 **[설치]**를 쓰세요.
- **접속했는데 빈 새 화면이 보일 때**: 2단계의 **[적용]** 또는 **[다시 적용]**을 누르세요.
- **접속 목록에 이 PC가 없을 때**: 접속한 구글 계정이 애드온에 표시된 **등록된 구글 계정**과 같은지 확인하세요. 크롬 프로필이 여러 개면 프로필마다 계정이 다를 수 있습니다.
- **"이 기기"가 아니라 "원격 기기"에 나올 때**: 표시만 다를 뿐 접속에는 문제가 없습니다.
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
