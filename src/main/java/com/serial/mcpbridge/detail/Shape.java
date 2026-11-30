package com.serial.mcpbridge.detail;

/** An implicit solid in op-local continuous grid coordinates. */
public abstract class Shape {
    /** Local bounding box: min x,y,z then max x,y,z. */
    public final double[] bb = new double[6];

    public abstract boolean in(double x, double y, double z);

    /** Material carried by the shape itself: -1 = use the op material, 0 = empty at this point. */
    public short own(double x, double y, double z) {
        return -1;
    }

    Shape bounds(double x1, double y1, double z1, double x2, double y2, double z2) {
        bb[0] = Math.min(x1, x2);
        bb[1] = Math.min(y1, y2);
        bb[2] = Math.min(z1, z2);
        bb[3] = Math.max(x1, x2);
        bb[4] = Math.max(y1, y2);
        bb[5] = Math.max(z1, z2);
        return this;
    }
}
