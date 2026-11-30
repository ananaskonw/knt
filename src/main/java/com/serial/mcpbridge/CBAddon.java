package com.serial.mcpbridge;

import mod.chiselsandbits.api.ChiselsAndBitsAddon;
import mod.chiselsandbits.api.IChiselAndBitsAPI;
import mod.chiselsandbits.api.IChiselsAndBitsAddon;

/** Discovered by Chisels and Bits through the annotation; receives the API instance. */
@ChiselsAndBitsAddon
public class CBAddon implements IChiselsAndBitsAddon {
    static volatile IChiselAndBitsAPI API;

    @Override
    public void onReadyChiselsAndBits(IChiselAndBitsAPI api) {
        API = api;
    }
}
