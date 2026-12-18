---
title: "Self-check"
description: Twenty minutes to find out whether you are ready for the course.
---

Answer each question on paper before you open the answer. Give yourself 20 minutes. If you miss more
than one question in a section, read the primer for that section first.

## C and C++

**1.** What is wrong with this function?

```cpp
std::string_view fan_name() {
    std::string name = "tunnel fan";
    return name;
}
```

<details>
<summary>Answer</summary>

The view points into `name`, which is destroyed when the function returns. Using the result is
undefined behavior.
</details>

**2.** A function holds a `std::lock_guard` and returns early from the middle. What happens to the
lock?

<details>
<summary>Answer</summary>

It is released. The guard's destructor runs on every way out of the scope. This is RAII.
</details>

**3.** Does `volatile` make `counter++` safe when an interrupt also changes `counter`?

<details>
<summary>Answer</summary>

No. `volatile` makes the compiler perform each read and write. The increment is still a read, a
change and a write, and an interrupt can land between them. Use an atomic or a critical section.
</details>

Primer: [cppreference](https://en.cppreference.com).

## Microcontrollers

**4.** A UART runs at 115200 baud, 8 data bits, no parity, 1 stop bit. About how long does a 60 byte
line take to send?

<details>
<summary>Answer</summary>

Each byte is 10 bits on the wire, so about 87 microseconds. Sixty bytes take about 5.2 milliseconds.
</details>

**5.** A 12-bit ADC has a 3.3 V reference. What voltage is one step?

<details>
<summary>Answer</summary>

3.3 / 4096, about 0.8 mV.
</details>

**6.** Why keep an interrupt handler short, and how do you hand the rest of the work to a thread?

<details>
<summary>Answer</summary>

While it runs, threads and interrupts of the same or lower priority wait. Hand over with a queue, a
semaphore or a work item, and do the slow part in the thread.
</details>

## RTOS

**7.** How does a mutex differ from a semaphore?

<details>
<summary>Answer</summary>

A mutex has an owner: only the thread that locked it may unlock it, and the kernel can raise the
owner's priority. A semaphore is a count that anyone may give or take.
</details>

**8.** What is priority inversion?

<details>
<summary>Answer</summary>

A high priority thread waits for something held by a low priority thread, and a middle priority
thread keeps the low one from running. The high one is now waiting on the middle one.
</details>

Primer: [Zephyr kernel introduction](https://docs.zephyrproject.org/latest/introduction/index.html).

## Feedback control

**9.** What separates closed loop control from open loop control?

<details>
<summary>Answer</summary>

Closed loop control measures the result and uses it to decide the next command. Open loop control
does not look.
</details>

**10.** A proportional controller holds a room below its setpoint and never gets there. Why?

<details>
<summary>Answer</summary>

Its output is zero when the error is zero. A room that loses heat needs some output to stay warm, so
some error must remain. Integral action removes it.
</details>

Primer: [Control Tutorials for MATLAB and Simulink](https://ctms.engin.umich.edu). You do not need
MATLAB to read the explanations.

## Git and Linux

**11.** You edited a file and have not committed. How do you throw the edit away?

<details>
<summary>Answer</summary>

`git restore <file>`.
</details>

**12.** What does `2>&1` do at the end of a command?

<details>
<summary>Answer</summary>

It sends error output to the same place as normal output.
</details>

Primer: [Pro Git](https://git-scm.com/book/en/v2).
