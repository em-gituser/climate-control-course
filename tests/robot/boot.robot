*** Settings ***
Suite Setup       Setup
Suite Teardown    Teardown
Test Setup        Start Node
Test Teardown     Test Teardown
Resource          ${RENODEKEYWORDS}

*** Variables ***
${ELF}       ${CURDIR}/../../build/zephyr/zephyr.elf
${SCRIPT}    ${CURDIR}/../../sim/renode/stm32f4_disco.resc

*** Keywords ***
Start Node
    Execute Command           $bin=@${ELF}
    Execute Script            ${SCRIPT}
    Create Terminal Tester    sysbus.usart2    defaultPauseEmulation=true

*** Test Cases ***
# No plant is attached here; tests/sim covers the closed loop.
# Keep the "climate-node:" prefix in expected lines. Without it Renode reads
# "step=10" as a named argument and the keyword fails.
Firmware Boots And Reports Ready
    Wait For Line On Uart    Booting Zephyr OS    timeout=5
    Wait For Line On Uart    climate-node: ready period_ms=1000    timeout=5

Without Sensor Readings The Node Stays In Safe Mode
    Wait For Line On Uart    climate-node: step=1 mode=safe heat=0 fan=50 cool=0    timeout=5
    Wait For Line On Uart    climate-node: step=10 mode=safe heat=0 fan=300 cool=0    timeout=15

Firmware Time Matches Simulated Time
    ${first}=     Wait For Line On Uart    climate-node: step=5 mode=    timeout=10
    ${second}=    Wait For Line On Uart    climate-node: step=15 mode=    timeout=15
    Should Be True    abs(${second.Timestamp} - ${first.Timestamp} - 10000) < 20
