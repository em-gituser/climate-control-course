# Module 0 end of module: bring up the plant link

A colleague has handed you a half-finished board bring-up. It builds without warnings, and the
simulation does not work. The node should read the house every second, control it, and report what it
reads.

## Your task

1. Get the node out of safe mode and keep it in automatic control from step 2.
2. Keep it failing safe: if readings stop, it must still go to safe mode.
3. Add the readings to each report line, after the existing fields, whenever a fresh reading arrived:

   ```
   climate-node: step=2 mode=auto heat=50 fan=100 cool=0 temp_mc=20007 rh_permille=599 co2_ppm=1503 nh3_ppb=10032
   ```

4. Stay within the size budget.

There is **more than one fault**.

## Try it

```sh
bash scripts/sim.sh 60
cat build-sim/console.log        # what the firmware printed
cat build-sim/link.log           # what arrived on the plant link
bash scripts/exercise.sh check m00-end
```

When it works, watch the house respond: from your own terminal run the dashboard command in the
repository README and open <http://localhost:8000>.

<details>
<summary>Hint 1: nothing gets through at all</summary>

Compare `console.log` with `link.log`. The runner reads USART3. Who decides which UART the firmware
calls `plant-link`?
</details>

<details>
<summary>Hint 2: the node talks but stays in safe mode</summary>

The runner types each reply into the simulated UART. Do not assume which character ends the line.
</details>

<details>
<summary>Hint 3: still in safe mode</summary>

Write down, for step 7, which messages have been sent by each side at the moment the timer fires.
The protocol is described in the repository README.
</details>
