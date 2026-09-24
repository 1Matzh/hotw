datablock StaticShapeData(hotwRigDefinition)
{
    shapeFile = "hotw/rigged/driver.dae";
};

new StaticShape(hotwRigActor)
{
    dataBlock = hotwRigDefinition;
    position = "0 0 -10000";
    scale = "1 1 1";
};
