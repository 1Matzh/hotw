// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
