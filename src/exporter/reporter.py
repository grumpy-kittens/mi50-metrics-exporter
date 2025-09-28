from typing import Iterable
from pathlib import Path

from prometheus_client import Gauge

from exporter.host import Host


# TODO:
# Power profile mode (what PM policy is active)
#   cat /sys/class/drm/card1/device/pp_power_profile_mode


class Reporter:
    _host: Host

    def __init__(self, host: Host) -> None:
        self._host = host

    def report(self, card_id: int) -> list[Gauge]:
        labels = self._create_labels(card_id)
        gauges: list[Gauge] = []

        gauges.extend(self._get_temps(card_id, labels))
        gauges.extend(self._get_power_caps(card_id, labels))
        gauges.extend(self._get_clocks(card_id, labels))
        gauges.append(self._get_gpu_busy_percent(card_id, labels))
        gauges.extend(self._get_mem_usage(card_id, labels))

        return gauges

    # region Gauges
    def _get_mem_usage(self, card_id: int, labels: dict[str, str]) -> Iterable[Gauge]:
        leaves = [
            "vram_total",
            "vram_used",
            "vis_vram_total",
            "vis_vram_used",
            "gtt_total",
            "gtt_used",
        ]
        base_path = Path(f"/sys/class/drm/card{card_id}/device")
        vals = self._host.execute(
            "grep",
            ".",
            *[str(p) for leaf in leaves for p in base_path.glob(f"mem_info_{leaf}")],
        )
        for i, val in enumerate(vals):
            (_, _, val) = val.partition(":")
            gauge = Gauge(
                f"mem_{leaves[i]}",
                f"GPU info metric for {leaves[i]} in bytes",
                labels.keys(),
                registry=None,
            )
            gauge.labels(*labels.values()).set(float(val))
            yield gauge

    def _get_gpu_busy_percent(self, card_id: int, labels: dict[str, str]) -> Gauge:
        r = self._host.execute(
            "cat", f"/sys/class/drm/card{card_id}/device/gpu_busy_percent"
        )
        gauge = Gauge(
            "gpu_busy_percent",
            "GPU busy percentage",
            labels.keys(),
            registry=None,
        )
        gauge.labels(*labels.values()).set(float(r[0]))
        return gauge

    def _get_clocks(self, card_id: int, labels: dict[str, str]) -> Iterable[Gauge]:
        leaves = [
            "sclk",
            "mclk",
            "socclk",
            "fclk",
        ]
        # 'pcie' can be added but value must be parsed differently
        # sample value '8.0GT/s, x16 773Mhz'
        base_path = Path(f"/sys/class/drm/card{card_id}/device")
        clock_vals = self._host.execute(
            "cat",
            *[str(p) for leaf in leaves for p in base_path.glob(f"pp_dpm_{leaf}")],
        )

        current_clocks_vals = filter(lambda val: val.endswith("*"), clock_vals)

        for i, val in enumerate(current_clocks_vals):
            (_, _, val) = val.partition(":")
            gauge = Gauge(
                f"clock_{leaves[i]}",
                f"GPU {leaves[i]} clock in MHz",
                labels.keys(),
                registry=None,
            )
            gauge.labels(*labels.values()).set(
                float(val.replace(" *", "").replace("Mhz", ""))
            )
            yield gauge

    def _get_power_caps(self, card_id: int, labels: dict[str, str]) -> Iterable[Gauge]:
        leaves = [
            "input",
            "cap",
            "cap_min",
            "cap_max",
            "cap_default",
        ]
        base_path = Path(f"/sys/class/drm/card{card_id}/device/hwmon")
        power_vals = self._host.execute(
            "grep",
            ".",
            *[str(p) for leaf in leaves for p in base_path.glob(f"*/power1_{leaf}")],
        )
        for i, val in enumerate(power_vals):
            (_, _, val) = val.partition(":")
            gauge = Gauge(
                f"power_{leaves[i]}",
                f"GPU {leaves[i]} power in Watts",
                labels.keys(),
                registry=None,
            )
            gauge.labels(*labels.values()).set(float(val) / 1e6)
            yield gauge

    def _get_temps(self, card_id: int, labels: dict[str, str]) -> Iterable[Gauge]:
        temp_labels = self._host.execute(
            "grep", ".", f"/sys/class/drm/card{card_id}/device/hwmon/*/temp*_label"
        )
        temps = self._host.execute(
            "grep", ".", f"/sys/class/drm/card{card_id}/device/hwmon/*/temp*_input"
        )

        for i, label_str in enumerate(temp_labels):
            (_, _, label) = label_str.partition(":")
            (_, _, temp) = temps[i].partition(":")
            gauge = Gauge(
                f"temp_{label}",
                f"GPU {label} temp in degrees C",
                labels.keys(),
                registry=None,
            )
            gauge.labels(*labels.values()).set(float(temp) / 1000)
            yield gauge

    # region

    # region Labels
    def _create_labels(self, card_id: int):
        labels: dict[str, str] = {}

        labels["gpu_id"] = f"card_{card_id}"
        labels["vbios_version"] = self._get_vbios_version(card_id)
        labels["gpu_performance_level"] = self._get_performance_level(card_id)

        return labels

    def _get_vbios_version(self, card_id: int) -> str:
        r = self._host.execute(
            "cat", f"/sys/class/drm/card{card_id}/device/vbios_version"
        )
        return r[0]

    def _get_performance_level(self, card_id: int) -> str:
        r = self._host.execute(
            "cat",
            f"/sys/class/drm/card{card_id}/device/power_dpm_force_performance_level",
        )
        return r[0]

    # region
