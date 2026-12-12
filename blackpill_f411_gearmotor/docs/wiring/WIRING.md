# Diff drive wiring

WeAct Black Pill STM32F411CE on a breadboard, two Cytron MD10C drivers, two Pololu #4755 gearmotors, a VL53L0X and a placeholder IMU.

![Breadboard view](wiring_breadboard.png)

Files:

- `wiring.fzz`: Fritzing 0.9.6 sketch. Breadboard view only. Schematic and PCB views show ratsnest lines.
- `wiring_breadboard.svg` / `.png`: breadboard view exported by Fritzing.
- `gen_wiring.py`: writes `wiring.fzz`. To move a signal, edit `PINS` and rerun the commands in its header.

The Fritzing sketch uses the core Blue Pill (STM32F103C8T6) part as a stand-in for the Black Pill. The side with B12…3V3 matches the Black Pill. The other side does not match pin for pin. Wire by the silkscreen labels, not by position. All other boxes are labelled stand-ins.

## Power

| From | To | Wire | Notes |
|---|---|---|---|
| Laptop USB | Black Pill USB-C | USB cable | Powers the MCU and carries CDC-ECM. |
| 12 V supply + | Left MD10C POWER+ | red | |
| 12 V supply + | Right MD10C POWER+ | red | |
| 12 V supply − | Left MD10C POWER− | black | |
| 12 V supply − | Right MD10C POWER− | black | |
| 12 V supply − | Black Pill GND | black | Common ground. One wire, no motor current. |

The 12 V supply only feeds the MD10C POWER terminals. Never connect it to the Black Pill 5V or 3V3 pins, and never feed motor current through USB.

## Left motor (old single motor)

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| PA8 | Left MD10C PWM | orange | TIM1_CH1, 20 kHz |
| PB0 | Left MD10C DIR | purple | GPIO |
| GND | Left MD10C GND | black | MD10C logic ground |
| PA8 | 10 kΩ to GND | – | Pull-down, keeps the motor off during reset |
| PB6 | Left encoder A | yellow | TIM4_CH1 |
| PB7 | Left encoder B | white | TIM4_CH2 |
| 5V | Left encoder Vcc | blue | |
| GND | Left encoder GND | green | |
| – | Left MD10C MA → motor M1 | red | Motor power lead |
| – | Left MD10C MB → motor M2 | black | Motor power lead |

## Right motor

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| PB1 | Right MD10C PWM | orange | TIM3_CH4, 20 kHz |
| PB12 | Right MD10C DIR | purple | GPIO |
| GND | Right MD10C GND | black | MD10C logic ground |
| PB1 | 10 kΩ to GND | – | Pull-down, keeps the motor off during reset |
| PA15 | Right encoder A | yellow | TIM2_CH1 |
| PB3 | Right encoder B | white | TIM2_CH2 |
| 5V | Right encoder Vcc | blue | |
| GND | Right encoder GND | green | |
| – | Right MD10C MA → motor M1 | red | Motor power lead |
| – | Right MD10C MB → motor M2 | black | Motor power lead |

The right motor is mirrored. Wire it the same way as the left one. Firmware Kconfig options invert its encoder and direction.

The encoder colours are the Pololu cable colours. Motor leads: red and black.

## VL53L0X (I2C1, address 0x29)

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VIN | red | |
| GND | GND | black | |
| PB8 | SCL | brown | I2C1 SCL |
| PB9 | SDA | grey | I2C1 SDA |
| – | GPIO1, XSHUT | – | Not connected |

## IMU – TBD

Chip not chosen yet. It shares I2C1 with the VL53L0X.

| Black Pill | Device pin | Wire | Notes |
|---|---|---|---|
| 3V3 | VCC | red | |
| GND | GND | black | |
| PB8 | SCL | brown | Shared with VL53L0X |
| PB9 | SDA | grey | Shared with VL53L0X |
| PB13 | INT | pink | Optional, unused for now |

Most breakouts carry their own I2C pull-ups. Check that the combined pull-up is not below about 2 kΩ.

## Notes

- The encoder needs at least 3.5 V, so it runs from the 5V pin (USB VBUS). 3V3 is too low. It powers up and down with the MCU.
- Encoder outputs swing to 5 V. PB6, PB7, PA15 and PB3 are 5 V tolerant (FT). FT pins only tolerate 5 V while the MCU is powered.
- PA15 and PB3 are JTAG pins. They are free because debug is SWD only.
- The MD10C needs at least 3 V for logic high. The F411 drives about 2.9 V or more at 8 mA, and the MD10C input draws far less. A 74AHCT125 buffer is the fallback.
- Put a 10 kΩ pull-down from each PWM pin (PA8, PB1) to GND, so the motors stay off while the MCU resets.
- All grounds meet at the Black Pill GND: both MD10C logic GNDs, both encoders, the sensors and the 12 V supply negative.
- Keep clear of PA0, PB5, PA6/PA7, PA9/PA10, PC13 and PB2. PA11/PA12 are USB. PA13/PA14 are SWD for the ST-Link.

## Breadboard sketch

```
                        [ 12 V supply ]
                         +12V      GND
                          |         |
        +-----------------+----+----+-------------------+
        |                      |    |                   |
 [ MD10C LEFT ]               (GND)              [ MD10C RIGHT ]
  POWER+ POWER-                 |                 POWER+ POWER-
  PWM  <- PA8        +----------+----------+        PWM  <- PB1
  DIR  <- PB0        |  Black Pill F411CE  |        DIR  <- PB12
  GND  -> GND        |  USB-C -> laptop    |        GND  -> GND
  MA MB              +---------------------+        MA MB
   |  |                                              |  |
 [ Pololu LEFT ]                                   [ Pololu RIGHT ]
  M1 M2  GND VCC  A   B                             M1 M2  GND VCC  A    B
         GND 5V  PB6 PB7                                   GND 5V  PA15 PB3

 [ VL53L0X ]  VIN=3V3  GND  SCL=PB8  SDA=PB9
 [ IMU TBD ]  VCC=3V3  GND  SCL=PB8  SDA=PB9  INT=PB13 (optional)
```
