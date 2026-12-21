import gmsh
import numpy as np
import sys

def add_line_refinement(p1, p2, h, ratio, ztop, influence_radius):
    """
    Refinar malla en torno a la línea [p1, p2] sobre la cara superior (z = ztop).

    Parámetros
    ----------
    p1, p2 : tupla (x, y)
        Coordenadas de los extremos de la línea sobre la cara superior.
    h : float
        Tamaño base de la malla.
    ratio : float
        Factor de refinamiento (ej. 0.2 => malla 5 veces más fina).
    ztop : float
        Coordenada z de la cara superior.
    influence_radius : float
        Radio de influencia de la zona refinada alrededor de la línea.
    """

    # Crear puntos y línea en la cara superior
    p1_tag = gmsh.model.occ.addPoint(p1[0], p1[1], ztop)
    p2_tag = gmsh.model.occ.addPoint(p2[0], p2[1], ztop)
    line_ref = gmsh.model.occ.addLine(p1_tag, p2_tag)
    gmsh.model.occ.synchronize()

    # Campo de distancia a la línea
    field_dist = gmsh.model.mesh.field.add("Distance")
    gmsh.model.mesh.field.setNumbers(field_dist, "EdgesList", [line_ref])

    # Campo de refinamiento Threshold
    field_th = gmsh.model.mesh.field.add("Threshold")
    gmsh.model.mesh.field.setNumber(field_th, "InField", field_dist)
    gmsh.model.mesh.field.setNumber(field_th, "SizeMin", h * ratio)  # cerca de la línea
    gmsh.model.mesh.field.setNumber(field_th, "SizeMax", h)          # lejos de la línea
    gmsh.model.mesh.field.setNumber(field_th, "DistMin", influence_radius)
    gmsh.model.mesh.field.setNumber(field_th, "DistMax", 2 * influence_radius)

    # Activar como malla de fondo
    gmsh.model.mesh.field.setAsBackgroundMesh(field_th)
    
    



def GenerateMesh(dimension, position, h, couplinglength, name, refined=None, Points=None, radius=None):
    # Crear directorios si no existen
    import os
    os.makedirs(os.path.dirname(name), exist_ok=True)
    gmsh.initialize()
    largo = dimension[0]
    ancho = dimension[1]
    alto = dimension[2]
    gmsh.model.add(name)
    
    if couplinglength>1.e-8:
        gmsh.model.occ.addPoint(position[0], position[1], position[2], h, 1)
        gmsh.model.occ.addPoint(position[0]+largo, position[1], position[2], h, 2)
        gmsh.model.occ.addPoint(position[0]+largo, position[1]+ancho, position[2], h, 3)
        gmsh.model.occ.addPoint(position[0], position[1]+ancho, position[2], h, 4)
        gmsh.model.occ.addPoint(position[0], position[1], position[2]+alto, h, 11)
        gmsh.model.occ.addPoint(position[0]+largo, position[1], position[2]+alto, h, 12)
        gmsh.model.occ.addPoint(position[0]+largo, position[1]+ancho, position[2]+alto, h, 13)
        gmsh.model.occ.addPoint(position[0], position[1]+ancho, position[2]+alto, h, 14)

        gmsh.model.occ.addPoint(position[0]+couplinglength, position[1]+couplinglength, position[2]+couplinglength, h, 21)
        gmsh.model.occ.addPoint(position[0]+largo-couplinglength, position[1]+couplinglength, position[2]+couplinglength, h, 22)
        gmsh.model.occ.addPoint(position[0]+largo-couplinglength, position[1]+ancho-couplinglength, position[2]+couplinglength, h, 23)
        gmsh.model.occ.addPoint(position[0]+couplinglength, position[1]+ancho-couplinglength, position[2]+couplinglength, h, 24)
        gmsh.model.occ.addPoint(position[0]+couplinglength, position[1]+couplinglength, position[2]+alto, h, 31)
        gmsh.model.occ.addPoint(position[0]+largo-couplinglength, position[1]+couplinglength, position[2]+alto, h, 32)
        gmsh.model.occ.addPoint(position[0]+largo-couplinglength, position[1]+ancho-couplinglength, position[2]+alto, h, 33)
        gmsh.model.occ.addPoint(position[0]+couplinglength, position[1]+ancho-couplinglength, position[2]+alto, h, 34)

        gmsh.model.occ.addLine(1, 2, 1)
        gmsh.model.occ.addLine(3, 2, 2)
        gmsh.model.occ.addLine(3, 4, 3)
        gmsh.model.occ.addLine(4, 1, 4)
        gmsh.model.occ.addLine(1, 11, 11)
        gmsh.model.occ.addLine(2, 12, 12)
        gmsh.model.occ.addLine(3, 13, 13)
        gmsh.model.occ.addLine(4, 14, 14)
        gmsh.model.occ.addLine(11, 12, 21)
        gmsh.model.occ.addLine(13, 12, 22)
        gmsh.model.occ.addLine(13, 14, 23)
        gmsh.model.occ.addLine(14, 11, 24)

        gmsh.model.occ.addLine(21, 22, 31)
        gmsh.model.occ.addLine(23, 22, 32)
        gmsh.model.occ.addLine(23, 24, 33)
        gmsh.model.occ.addLine(24, 21, 34)
        gmsh.model.occ.addLine(21, 31, 41)
        gmsh.model.occ.addLine(22, 32, 42)
        gmsh.model.occ.addLine(23, 33, 43)
        gmsh.model.occ.addLine(24, 34, 44)
        gmsh.model.occ.addLine(31, 32, 51)
        gmsh.model.occ.addLine(33, 32, 52)
        gmsh.model.occ.addLine(33, 34, 53)
        gmsh.model.occ.addLine(34, 31, 54)

        gmsh.model.occ.addCurveLoop([4, 11, -24, -14], 4)   # x = 0
        gmsh.model.occ.addCurveLoop([2, 12, -22, -13], 2)   # x = 1
        gmsh.model.occ.addCurveLoop([1, 12, -21, -11], 1)   # y = 0
        gmsh.model.occ.addCurveLoop([3, 14, -23, -13], 3)   # y = 1
        gmsh.model.occ.addCurveLoop([4, 1, -2, 3], 5)       # z = 0
        gmsh.model.occ.addCurveLoop([24, 21, -22, 23], 6)   # z = 1

        gmsh.model.occ.addCurveLoop([34, 41, -54, -44], 14)   # x = 0
        gmsh.model.occ.addCurveLoop([32, 42, -52, -43], 12)   # x = 1
        gmsh.model.occ.addCurveLoop([31, 42, -51, -41], 11)   # y = 0
        gmsh.model.occ.addCurveLoop([33, 44, -53, -43], 13)   # y = 1
        gmsh.model.occ.addCurveLoop([34, 31, -32, 33], 15)    # z = 0
        gmsh.model.occ.addCurveLoop([54, 51, -52, 53], 16)    # z = 1

        for i in range(6):
            gmsh.model.occ.addPlaneSurface([i+1], i+1)
            gmsh.model.occ.addPlaneSurface([i+11], i+11)
        gmsh.model.occ.addSurfaceLoop([1,2,3,4,5,6], 1)
        gmsh.model.occ.addVolume([1], 1)
        gmsh.model.occ.synchronize()
        gmsh.model.occ.fragment([(3, 1)], [(2, 11), (2, 12), (2, 13), (2, 14), (2, 15)])
        gmsh.model.occ.synchronize()

        gmsh.model.occ.mesh.setSize([(0, 1), (0, 2), (0, 3), (0, 4), (0, 11),
                                     (0, 12), (0, 13), (0, 14)], h * 3)
    else:
        gmsh.model.occ.addPoint(position[0], position[1], position[2], h, 1)
        gmsh.model.occ.addPoint(position[0]+largo, position[1], position[2], h, 2)
        gmsh.model.occ.addPoint(position[0]+largo, position[1]+ancho, position[2], h, 3)
        gmsh.model.occ.addPoint(position[0], position[1]+ancho, position[2], h, 4)
        gmsh.model.occ.addPoint(position[0], position[1], position[2]+alto, h, 11)
        gmsh.model.occ.addPoint(position[0]+largo, position[1], position[2]+alto, h, 12)
        gmsh.model.occ.addPoint(position[0]+largo, position[1]+ancho, position[2]+alto, h, 13)
        gmsh.model.occ.addPoint(position[0], position[1]+ancho, position[2]+alto, h, 14)

        gmsh.model.occ.addLine(1, 2, 1)
        gmsh.model.occ.addLine(3, 2, 2)
        gmsh.model.occ.addLine(3, 4, 3)
        gmsh.model.occ.addLine(4, 1, 4)
        gmsh.model.occ.addLine(1, 11, 11)
        gmsh.model.occ.addLine(2, 12, 12)
        gmsh.model.occ.addLine(3, 13, 13)
        gmsh.model.occ.addLine(4, 14, 14)
        gmsh.model.occ.addLine(11, 12, 21)
        gmsh.model.occ.addLine(13, 12, 22)
        gmsh.model.occ.addLine(13, 14, 23)
        gmsh.model.occ.addLine(14, 11, 24)

        gmsh.model.occ.addCurveLoop([4, 11, -24, -14], 4)   # x = 0
        gmsh.model.occ.addCurveLoop([2, 12, -22, -13], 2)   # x = 1
        gmsh.model.occ.addCurveLoop([1, 12, -21, -11], 1)   # y = 0
        gmsh.model.occ.addCurveLoop([3, 14, -23, -13], 3)   # y = 1
        gmsh.model.occ.addCurveLoop([4, 1, -2, 3], 5)       # z = 0
        gmsh.model.occ.addCurveLoop([24, 21, -22, 23], 6)   # z = 1
        for i in range(6):
            gmsh.model.occ.addPlaneSurface([i+1], i+1)

        gmsh.model.occ.addSurfaceLoop([1,2,3,4,5,6], 1)
        gmsh.model.occ.addVolume([1], 1)

        #gmsh.model.occ.synchronize()
        #gmsh.model.addPhysicalGroup(1, [1, 2, 4], 5)
        #gmsh.model.addPhysicalGroup(2, [1], name="My surface")

        # Mesh sizes associated to geometrical points can be set by passing a vector of
        # (dim, tag) pairs for the corresponding points:
        gmsh.model.occ.mesh.setSize([(0, 1), (0, 2), (0, 3), (0, 4), (0, 11),
                                     (0, 12), (0, 13), (0, 14)], h * 3)
    gmsh.model.occ.synchronize()
    
    tags4 = []  # x = 0
    tags2 = []  # x = 1
    tags1 = []  # y = 0
    tags3 = []  # y = 1
    tags5 = []  # z = 0
    tags6 = []  # z = 1
    surfaces = gmsh.model.getEntities(2)
    for dim, tag in surfaces:
        xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(dim, tag)
        print(dim,tag,xmin,xmax)
        if abs(xmin-xmax) <1e-4:
            if abs(xmin-position[0])<1e-4:
                tags4.append(tag)
            elif abs(xmin-position[0]-dimension[0]) <1e-4:
                tags2.append(tag)
        elif abs(ymin-ymax)<1e-4:
            if abs(ymin-position[1]) <1e-4:
                tags1.append(tag)
            elif abs(ymin-position[1]-dimension[1])<1e-4:
                tags3.append(tag)
        elif abs(zmin-zmax) <1e-4:
            if abs(zmin-position[2]) <1e-4:
                tags5.append(tag)
            elif abs(zmin-position[2]-dimension[2]) <1e-4:
                tags6.append(tag)
    print(tags1)
    gmsh.model.addPhysicalGroup(2, tags1, 1, "x=0")
    gmsh.model.addPhysicalGroup(2, tags2, 2, "x=1")
    gmsh.model.addPhysicalGroup(2, tags3, 3, "y=0")
    gmsh.model.addPhysicalGroup(2, tags4, 4, "y=1")
    gmsh.model.addPhysicalGroup(2, tags5, 5, "z=0")
    gmsh.model.addPhysicalGroup(2, tags6, 6, "z=1")

    volumes = gmsh.model.getEntities(3)
    tagsvol = []
    for dim, tag in volumes:
        xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(dim, tag)
        tagsvol.append(tag)
    gmsh.model.addPhysicalGroup(3, tagsvol, 1, "The volume")

    if refined is not None:
        print("ESTAMOS REFINANDO")
        ztop = position[2] + alto
        p1 = Points[0,:]
        p2 = Points[1,:]
        add_line_refinement(p1, p2, h, ratio=refined, ztop=ztop, influence_radius=radius)


    gmsh.model.mesh.generate(3)
    meshfile = name + "_" + str(h) + ".mesh"
    #gmsh.option.setNumber("Mesh.SaveAll", 0)
    #gmsh.write(meshfile1)
    if '-nopopup' not in sys.argv:
        gmsh.fltk.run() 
    # --- Obtener nodos ---
    nodeTags, nodeCoords, _ = gmsh.model.mesh.getNodes()
    node_index = {tag: i for i, tag in enumerate(nodeTags)}

    # --- Tetraedros ---
    tetras = []
    for (dim, phys_id) in gmsh.model.getPhysicalGroups(3):
        entities = gmsh.model.getEntitiesForPhysicalGroup(dim, phys_id)
        for e in entities:
            elemTypes, elemTags, nodeTagsTet = gmsh.model.mesh.getElements(dim, e)
            for nt in nodeTagsTet:
                for i in range(len(nt)//4):
                    tet_nodes = nt[i*4:(i+1)*4]
                    tetras.append(list(tet_nodes) + [phys_id])

    # --- Nodos usados en tetraedros ---
    used_nodes_tet = set()
    for tet in tetras:
        used_nodes_tet.update(tet[:-1])

    # --- Triángulos frontera (solo válidos si todos sus nodos están en un tetra) ---
    triangles = []
    for (dim, phys_id) in gmsh.model.getPhysicalGroups(2):
        entities = gmsh.model.getEntitiesForPhysicalGroup(dim, phys_id)
        for e in entities:
            elemTypes, elemTags, nodeTagsTri = gmsh.model.mesh.getElements(dim, e)
            for nt in nodeTagsTri:
                for i in range(len(nt)//3):
                    tri_nodes = nt[i*3:(i+1)*3]
                    if all(n in used_nodes_tet for n in tri_nodes):  # <- FILTRO
                        triangles.append(list(tri_nodes) + [phys_id])

    # --- Nodos finales usados (tetra + tri válidos) ---
    used_nodes = sorted(list(used_nodes_tet.union(*(set(tri[:-1]) for tri in triangles))))

    # --- Renumerar nodos ---
    new_map = {old: i+1 for i, old in enumerate(used_nodes)}

    # --- Lista de nodos (coordenadas) ---
    nodes = []
    for n in used_nodes:
        idx = node_index[n]
        x, y, z = nodeCoords[3*idx], nodeCoords[3*idx+1], nodeCoords[3*idx+2]
        nodes.append((x, y, z))

    # --- Conectividades actualizadas ---
    triangles = [[new_map[n] for n in tri[:-1]] + [tri[-1]] for tri in triangles]
    tetras    = [[new_map[n] for n in tet[:-1]] + [tet[-1]] for tet in tetras]

    # --- Escribir .mesh ---
    with open(meshfile, "w") as f:
        f.write("MeshVersionFormatted 1\n\n")
        f.write("Dimension 3\n\n")

        f.write("Vertices\n")
        f.write(f"{len(nodes)}\n")
        for (x, y, z) in nodes:
            f.write(f"{x} {y} {z} 0\n")

        f.write("\nTriangles\n")
        f.write(f"{len(triangles)}\n")
        for tri in triangles:
            f.write(" ".join(map(str, tri)) + "\n")

        f.write("\nTetrahedra\n")
        f.write(f"{len(tetras)}\n")
        for tet in tetras:
            f.write(" ".join(map(str, tet)) + "\n")

        f.write("\nEnd\n")

    gmsh.finalize()