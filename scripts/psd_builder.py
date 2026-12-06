# -*- coding: utf-8 -*-
"""Minimal multi-layer RGB PSD writer with per-layer transparency.

Layer ordering note (verified against pytoshop):
    The PSD layer-record list is stored bottom-to-top, i.e. the record that
    Photoshop shows at the TOP of the panel must be written LAST. This builder
    accepts `layers` in panel top-to-bottom order and reverses the record list
    internally, so callers do not need to think about it.

Dependencies: pytoshop, numpy, Pillow.
"""
import numpy as np
from pytoshop import core, enums
from pytoshop.layers import (
    ChannelImageData, LayerRecord, LayerInfo, LayerAndMaskInfo,
)
from pytoshop.image_data import ImageData
from pytoshop.tagged_block import UnicodeLayerName


def _channel(rgba, idx):
    return rgba[:, :, idx].astype(np.uint8, copy=True)


def build_psd(layers, merged_rgb, out_path,
              compression=enums.Compression.raw):
    """Write a layered PSD.

    Args:
        layers: list of (name, rgba ndarray HxWx4). Panel order: index 0 = top.
        merged_rgb: HxWx3 uint8 flattened composite preview.
        out_path: destination .psd path.
    """
    H, W = merged_rgb.shape[:2]
    records = []

    # layers is top-to-bottom; PSD records are written bottom-to-top.
    for name, rgba in reversed(layers):
        rgba = rgba.astype(np.uint8)
        channels = {
            int(enums.ChannelId.red): ChannelImageData(image=_channel(rgba, 0)),
            int(enums.ChannelId.green): ChannelImageData(image=_channel(rgba, 1)),
            int(enums.ChannelId.blue): ChannelImageData(image=_channel(rgba, 2)),
            int(enums.ChannelId.transparency): ChannelImageData(
                image=_channel(rgba, 3)),
        }
        rec = LayerRecord(
            top=0, left=0, bottom=H, right=W,
            blend_mode=enums.BlendMode.normal,
            opacity=255, visible=True, name="layer", channels=channels,
            blocks=[UnicodeLayerName(name=name)],
        )
        records.append(rec)

    layer_info = LayerInfo(layer_records=records, use_alpha_channel=False)
    lmi = LayerAndMaskInfo(layer_info=layer_info)

    comp = np.transpose(merged_rgb.astype(np.uint8), (2, 0, 1))
    idata = ImageData(channels=comp, compression=compression)

    psd = core.PsdFile(
        version=enums.Version.version_1,
        num_channels=3, height=H, width=W,
        depth=enums.ColorDepth.depth8,
        color_mode=enums.ColorMode.rgb,
        layer_and_mask_info=lmi,
        image_data=idata,
        compression=compression,
    )
    with open(out_path, "wb") as f:
        psd.write(f)
    return out_path
