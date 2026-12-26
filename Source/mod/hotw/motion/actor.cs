// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
// See LICENSE or the packaged hotw/code-license.txt for the full terms.
datablock StaticShapeData(hotwRigDefinition)
{
    shapeFile = "hotw/motion/driver.dae";
};

new StaticShape(hotwRigActor)
{
    dataBlock = hotwRigDefinition;
    position = "0 0 -10000";
    scale = "1 1 1";
};
