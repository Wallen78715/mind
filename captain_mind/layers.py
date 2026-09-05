"""Captain layers — logically separate, boundaries enforced.

  CAPTAIN BODY   — approved 3D model / rig / face / mane / clothing / animation
  CAPTAIN VOICE  — approved voice identity / speech / prosody
  CAPTAIN MIND   — reasoning / planning / identity / memory interfaces / creator model
  CAPTAIN POWERS — tools / Hollywood Zero / coding / research / rendering / comms
  CAPTAIN VAULT  — private persistent environment

CM-01A implements interfaces and boundaries ONLY. Body, Voice and Vault
embodiment remain NOT CONNECTED and cannot be connected without a real
proven adapter plus founder involvement (NEEDS EBRAHIM path).
"""
import enum

from .capability import CapabilityState


class CaptainLayer(str, enum.Enum):
    BODY = "CAPTAIN_BODY"
    VOICE = "CAPTAIN_VOICE"
    MIND = "CAPTAIN_MIND"
    POWERS = "CAPTAIN_POWERS"
    VAULT = "CAPTAIN_VAULT"


class LayerBoundaryError(Exception):
    pass


class LayerRegistry:
    FILE = "layers.json"

    DEFAULTS = {
        CaptainLayer.BODY.value: CapabilityState.NOT_CONNECTED.value,
        CaptainLayer.VOICE.value: CapabilityState.NOT_CONNECTED.value,
        CaptainLayer.MIND.value: CapabilityState.LOCAL_REAL.value,
        CaptainLayer.POWERS.value: CapabilityState.ADAPTER_READY.value,
        CaptainLayer.VAULT.value: CapabilityState.NOT_CONNECTED.value,
    }

    def __init__(self, store, audit):
        self.store = store
        self.audit = audit
        self._layers = store.read_json(self.FILE)
        if self._layers is None:
            self._layers = dict(self.DEFAULTS)
            store.write_json(self.FILE, self._layers)
            self.audit.append({"event": "LAYERS_INITIALIZED", "layers": self._layers})

    def status(self, layer) -> str:
        layer = CaptainLayer(layer)
        return self._layers[layer.value]

    def all_status(self) -> dict:
        return dict(self._layers)

    def connect(self, layer):
        """CM-01A: embodiment layers cannot be connected. Fail closed,
        truthfully, and audit the attempt."""
        layer = CaptainLayer(layer)
        self.audit.append({
            "event": "LAYER_CONNECT_REFUSED",
            "layer": layer.value,
            "reason": "CM-01A implements interfaces only; real adapter + founder approval required",
        })
        raise LayerBoundaryError(
            f"{layer.value} cannot be connected in CM-01A: "
            f"no proven adapter exists; state remains '{self._layers[layer.value]}'"
        )
