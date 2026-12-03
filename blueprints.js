// Richer per-family templates for recognizability. Owner: Jaden. See AGENTS.md ("recognizability").
// COORD(jaden): loaded over `grammars` by one line in browser-engine.js; same tuple format:
// [parent index, axis 0=x 1=y 2=z, sign, offset along the transverse axis (x if axis is y or z, else y), role].
// Roles orient the candy: long = biggest along x, longY = biggest along y, tall = biggest along z
// (thin in y), wheel = disc standing in the x-z plane, flat = thin in z, small = as is.
// Opt-in: only used when the lab URL has ?blueprints. Measured with rating/spotcheck.py.
export const blueprints = {
  // fuselage, two wings, nose, tail fin, two tail planes, cockpit
  "airplane": [[-1,0,0,0,"long"],[0,1,1,.15,"longY"],[0,1,-1,.15,"longY"],[0,0,1,0,"small"],[0,2,1,-.85,"tall"],
               [0,1,1,-.85,"small"],[0,1,-1,-.85,"small"],[0,2,1,.45,"small"]],
  // hull, mast, mainsail behind the mast, jib in front, flag
  "sailboat": [[-1,0,0,0,"long"],[0,2,1,.1,"tall"],[1,0,-1,0,"tall"],[1,0,1,0,"tall"],[1,2,1,0,"small"]],
  // torso, head, two arms hanging at the sides, two legs, two feet, antenna
  "robot": [[-1,0,0,0,"tall"],[0,2,1,0,"small"],[0,1,1,0,"tall"],[0,1,-1,0,"tall"],[0,2,-1,-.5,"tall"],[0,2,-1,.5,"tall"],
            [4,0,-1,0,"small"],[5,0,1,0,"small"],[1,2,1,0,"small"]],
  // low body, four wheels, cockpit, rear wing, nose
  "race car": [[-1,0,0,0,"long"],[0,1,1,-.7,"wheel"],[0,1,-1,-.7,"wheel"],[0,1,1,.7,"wheel"],[0,1,-1,.7,"wheel"],
               [0,2,1,0,"small"],[0,2,1,-.9,"longY"],[0,0,1,0,"small"]],
  // boiler, cab at the back, smokestack at the front, six wheels, cowcatcher
  "locomotive": [[-1,0,0,0,"long"],[0,2,1,-.7,"tall"],[0,2,1,.7,"tall"],[0,1,1,-.7,"wheel"],[0,1,-1,-.7,"wheel"],
                 [0,1,1,0,"wheel"],[0,1,-1,0,"wheel"],[0,1,1,.7,"wheel"],[0,1,-1,.7,"wheel"],[0,0,1,0,"small"]],
  // base, three stacked shafts, spire
  "tower": [[-1,0,0,0,"flat"],[0,2,1,0,"tall"],[1,2,1,0,"tall"],[2,2,1,0,"tall"],[3,2,1,0,"small"]],
  // body, four flat wings, two antennae
  "butterfly": [[-1,0,0,0,"long"],[0,1,1,.4,"flat"],[0,1,-1,.4,"flat"],[0,1,1,-.4,"flat"],[0,1,-1,-.4,"flat"],
                [0,0,1,0,"small"]],
  // deck, two piers below, two towers above, middle pier
  "bridge": [[-1,0,0,0,"long"],[0,2,-1,-.8,"tall"],[0,2,-1,.8,"tall"],[0,2,1,-.8,"tall"],[0,2,1,.8,"tall"],[0,2,-1,0,"tall"]],
  // body, two long panels each side, dish, antenna
  "satellite": [[-1,0,0,0,"small"],[0,1,1,0,"longY"],[0,1,-1,0,"longY"],[1,1,1,0,"longY"],[2,1,-1,0,"longY"],
                [0,2,1,0,"wheel"],[5,2,1,0,"small"]],
  // walls, wide roof slab, narrower ridge, chimney, door
  "house": [[-1,0,0,0,"long"],[0,2,1,0,"flat"],[1,2,1,0,"long"],[1,2,1,.75,"small"],[0,1,-1,0,"small"]],
  // body, head up front, snout, four legs, tail, two ears
  "dog": [[-1,0,0,0,"long"],[0,2,1,.85,"small"],[1,0,1,0,"small"],[0,2,-1,-.8,"tall"],[0,2,-1,.8,"tall"],
          [0,2,-1,-.4,"tall"],[0,2,-1,.4,"tall"],[0,2,1,-.9,"small"],[1,2,1,-.4,"small"],[1,2,1,.4,"small"]],
  // chassis, cab at the front, cargo box behind, six wheels
  "truck": [[-1,0,0,0,"long"],[0,2,1,.75,"tall"],[0,2,1,-.4,"long"],[0,1,1,-.7,"wheel"],[0,1,-1,-.7,"wheel"],
            [0,1,1,.7,"wheel"],[0,1,-1,.7,"wheel"],[0,1,1,0,"wheel"],[0,1,-1,0,"wheel"]],
  // pot, stem, bloom, four petals, two leaves
  "flower": [[-1,0,0,0,"wheel"],[0,2,1,0,"tall"],[1,2,1,0,"small"],[2,0,1,0,"flat"],[2,0,-1,0,"flat"],
             [2,1,1,0,"flat"],[2,1,-1,0,"flat"],[1,0,1,-.2,"small"],[1,0,-1,.2,"small"]],
  // seat, backrest standing on one edge, four legs
  "chair": [[-1,0,0,0,"flat"],[0,1,1,0,"tall"],[0,2,-1,-.8,"tall"],[0,2,-1,.8,"tall"],[0,2,-1,-.3,"tall"],[0,2,-1,.3,"tall"]],
};
