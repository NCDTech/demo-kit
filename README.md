# demo-kit

앤씨디텍이 돌리고 있는 데모를 따라 만들 수 있게 정리했습니다. 하나는 설비 모니터링 장치, 하나는 가상 PLC입니다.

*Two demos you can rebuild: an 8-board condition-monitoring setup (wiring, pins, parts) and a virtual PLC that runs in your browser. Documents are in Korean.*

![불이 켜진 센서 보드들과 앤씨디텍 이름표가 붙은 네트워크 보드](monitoring/img/device.jpg)

## 가상 PLC부터 열어 보기

설치할 것이 없습니다. 내려받아 `virtual-plc/index.html`을 브라우저로 여세요.

```
git clone https://github.com/NCDTech/demo-kit
```

단추를 누르면 래더의 어느 줄에 불이 들어오는지 보입니다. 같은 화면에서 프로그램을 고쳐 바로 실행할 수도 있습니다.

프로그램이 안전 조건을 지키는지는 검사기가 봅니다. Python 3.9 이상이면 됩니다.

```
python demo-kit/virtual-plc/check.py
```

자세한 설명: [virtual-plc](virtual-plc/README.md)

## 모니터링 장치 따라 만들기

네트워크 보드 한 장이 통신선 두 가닥으로 나머지 일곱 장의 값을 모읍니다.

| 모듈 | 보드 | 센서 | 주소 |
|---|---|---|---|
| 네트워크 | ESP32-S3 N16R8 | 없음 (값을 모읍니다) | 마스터 |
| 온도와 빛 | RP2040-Zero | SCD40 1개, BH1750 3개 | 0x50 |
| 소리 | ESP32-C3 SuperMini | INMP441 1개 | 0x40 |
| 진동 3장 | ESP32-C3 (작은 화면 포함) | BMI160 4개, BMI270 2개 | 0x10, 0x11, 0x12 |
| 거리 | RP2040-Zero | HC-SR04 5개 | 0x20 |
| 카메라 | ESP32-CAM | OV2640 | 0x30 |

1. [구성](monitoring/system.md): 센서 보드부터 화면까지 어떻게 이어지는지
2. [부품 목록](monitoring/parts.md): 이름과 개수
3. [배선](monitoring/wiring.md): 보드마다 그림과 핀 표, 켜기 전에 볼 것

## 들어 있는 것과 없는 것

| 내용 | 상태 |
|---|---|
| 구성, 배선 그림, 핀 표, 부품 목록 | v0.1 |
| 가상 PLC, 전체 프로그램, 검사기 | v0.1 |
| 온도와 빛을 재는 보드 프로그램 | [home-monitor](https://github.com/NCDTech/home-monitor)에 있습니다 |
| 나머지 보드 프로그램 | 차례로 올립니다 |
| 이상 징후 계산, 기록이 쌓이는 AI, PLC 원격 조작 | 넣지 않았습니다. [데모와 상담](https://ncdtech.org/consult/)으로 보여 드립니다 |

## 안전

모니터링 장치는 5V 저전압으로, PLC는 화면 속 가상 PLC로 연습합니다. 220V 배선과 실제 설비 조작은 다루지 않습니다. 실제 설비의 비상정지는 프로그램에만 맡기지 않고 안전 회로로 따로 끊어야 합니다.

## 가져다 쓰기

```
출처: 앤씨디텍 (NCDTech) https://ncdtech.org
```

- 코드는 [MIT](LICENSE), 글과 그림은 [CC BY 4.0](LICENSE-docs)입니다. 출처를 적으면 수업과 유료 강의에도 쓸 수 있습니다.
- 앤씨디텍의 이름과 로고를 자기 제품 이름처럼 쓰는 것은 빼 주세요.
- 안 되는 점은 Issues에 적어 주세요. 고친 것은 Pull request로 받습니다.

[홈페이지](https://ncdtech.org) / [교육](https://ncdtech.org/education/) / [YouTube](https://www.youtube.com/@NCDTech-Ai)
