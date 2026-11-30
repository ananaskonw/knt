package com.serial.mcpbridge.client;

import net.minecraft.entity.EntityLivingBase;
import net.minecraft.inventory.EntityEquipmentSlot;
import net.minecraft.item.ItemStack;
import net.minecraft.util.EnumHandSide;
import net.minecraft.world.World;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;

import java.util.Collections;

/** Invisible client-only entity used as the render view for screenshots. Never spawned in the world. */
@SideOnly(Side.CLIENT)
public class CameraEntity extends EntityLivingBase {

    public CameraEntity(World world) {
        super(world);
        setSize(0.1F, 0.1F);
        noClip = true;
    }

    public void place(double x, double y, double z, float yaw, float pitch) {
        posX = prevPosX = lastTickPosX = x;
        posY = prevPosY = lastTickPosY = y;
        posZ = prevPosZ = lastTickPosZ = z;
        rotationYaw = prevRotationYaw = yaw;
        rotationPitch = prevRotationPitch = pitch;
        rotationYawHead = prevRotationYawHead = yaw;
        renderYawOffset = prevRenderYawOffset = yaw;
        setPosition(x, y, z);
    }

    @Override
    public float getEyeHeight() {
        return 0F;
    }

    @Override
    public Iterable<ItemStack> getArmorInventoryList() {
        return Collections.emptyList();
    }

    @Override
    public ItemStack getItemStackFromSlot(EntityEquipmentSlot slot) {
        return ItemStack.EMPTY;
    }

    @Override
    public void setItemStackToSlot(EntityEquipmentSlot slot, ItemStack stack) {
    }

    @Override
    public EnumHandSide getPrimaryHand() {
        return EnumHandSide.RIGHT;
    }
}
