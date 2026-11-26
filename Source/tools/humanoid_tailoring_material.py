# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Metric garment joins: recessed seams, twin lockstitch and a closed placket."""
from refine_original_driver_textures import tailoring

def layers(t,p,color,height):
 xyz=t.node('SeparateXYZ','Tailoring in rest-space metres');t.set(xyz,0,p)
 x,y,z=(xyz.outputs[k]for k in ('X','Y','Z'));ax=t.math('ABSOLUTE',x)
 def band(value,a,b,feather=.008):return t.mul(t.ramp(value,a-feather,a),t.math('SUBTRACT',1.,t.ramp(value,b,b+feather)))
 torso=t.math('SUBTRACT',1.,t.ramp(ax,.17,.20));legs=t.mul(band(z,.22,.90),t.ramp(ax,.055,.075))
 seams=[]
 # Shoulder/armhole joins close around the entire cloth shell.
 shoulder=t.add(ax,-.170,t.mul(y,.18),t.mul(t.math('SUBTRACT',z,1.41),.20))
 seams.append((shoulder,t.add(z,t.mul(y,1.7)),t.mul(band(z,1.285,1.49),band(ax,.11,.25))))
 shoulder_yoke=t.add(z,-1.501,t.mul(ax,.10))
 seams.append((shoulder_yoke,t.add(ax,t.mul(y,.5)),band(ax,.052,.195)))
 # Under-sleeve construction, cuff joins, and the trouser's outside join.
 arm=t.mul(band(ax,.21,.655),band(z,1.31,1.50))
 seams.append((t.math('SUBTRACT',y,.025),ax,t.mul(arm,t.math('SUBTRACT',1.,t.ramp(z,1.405,1.425)))))
 seams.append((t.math('SUBTRACT',ax,.657),t.add(y,z),band(z,1.32,1.49)))
 seams.append((t.math('SUBTRACT',y,.014),z,legs))
 for level in (1.028,1.224):seams.append((t.math('SUBTRACT',z,level),t.add(x,y),torso))
 # One visible closure edge, offset to the right. There is no light center
 # strip over the print: the closed flap shares the continuous dyed cloth.
 front=t.mul(t.math('SUBTRACT',1.,t.ramp(y,-.055,-.02)),band(z,.93,1.464),band(ax,0,.10))
 seams.append((t.math('SUBTRACT',x,.022),z,front))
 # Subtle knee and ankle reinforcement seams complement the major joins.
 for level in (.245,.465,.56):seams.append((t.math('SUBTRACT',z,level),t.add(x,y),legs))
 grooves=[];threads=[]
 for distance,along,gate in seams:
  g,s=tailoring(t,distance,along,gate,.0026);grooves.append(g);threads.append(s)
 groove=t.maximum(*grooves);thread=t.maximum(*threads)
 color=t.mix(t.mul(groove,.40),color,(.24,.25,.24,1),'Recessed cloth joins • not painted piping')
 color=t.mix(t.mul(thread,.82),color,(.70,.70,.65,1),'Raised twin rows of individual stitches')
 # Narrow quilting rows on the outer sleeve and trouser panels. These are
 # thread points rather than dark full-width graphic bars.
 sleeve_rows=t.math('PINGPONG',t.mul(ax,1/.050),1.)
 sleeve_d=t.mul(t.math('SUBTRACT',sleeve_rows,.50),.050)
 leg_rows=t.math('PINGPONG',t.mul(z,1/.060),1.)
 leg_d=t.mul(t.math('SUBTRACT',leg_rows,.50),.060)
 sleeve_gate=t.mul(arm,band(y,-.12,.005),band(z,1.34,1.49))
 leg_gate=t.mul(legs,band(y,-.11,-.045))
 quilting=t.maximum(t.mul(t.line(sleeve_d,.00013,.00012),sleeve_gate,t.ramp(t.math('SINE',t.mul(z,2600)),-.1,.2)),t.mul(t.line(leg_d,.00013,.00012),leg_gate,t.ramp(t.math('SINE',t.mul(x,2600)),-.1,.2)))
 color=t.mix(t.mul(quilting,.38),color,(.64,.65,.61,1),'Fine reinforcement lockstitch')
 height=t.add(height,t.mul(thread,.00027),t.mul(quilting,.00012),t.mul(groove,-.00020))
 return color,height
