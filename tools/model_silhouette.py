import bpy, math, sys
argv=sys.argv[sys.argv.index("--")+1:]; MODEL,OUTP=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=MODEL)
sc=bpy.context.scene; o=[x for x in sc.objects if x.type=="MESH"][0]
import bmesh; bm=bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(e.calc_length()>0.5 for e in f.edges)], context="FACES"); bm.to_mesh(o.data)
m=bpy.data.materials.new("w"); m.use_nodes=True; N=m.node_tree.nodes; N.clear()
e=N.new("ShaderNodeEmission"); out=N.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(e.outputs[0],out.inputs[0]); o.data.materials.append(m)
cd=bpy.data.cameras.new("c"); cd.type="ORTHO"; cd.ortho_scale=2.4
cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-5,0); cam.rotation_euler=(math.radians(90),0,0)
sc.render.resolution_x=sc.render.resolution_y=1200; sc.render.film_transparent=True
sc.render.engine="CYCLES"; sc.cycles.samples=1; sc.render.filepath=OUTP; bpy.ops.render.render(write_still=True)
