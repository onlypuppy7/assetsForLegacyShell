import numpy as np
from PIL import Image
from pygltflib import GLTF2, Mesh, Node, Buffer, BufferView, Accessor, Scene, Asset
import struct

# Load the input image and divide it into 16x16 tiles
def load_and_split_image(image_path):
    img = Image.open(image_path).convert("RGBA")
    width, height = img.size
    tiles = []

    for y in range(0, height, 16):
        for x in range(0, width, 16):
            tile = img.crop((x, y, x + 16, y + 16))
            tiles.append(np.array(tile))

    return tiles

# Generate the mesh data for a single tile
def generate_mesh(image_array, tile_index):
    vertices = []
    colors = []
    indices = []
    index_offset = 0

    for y in range(16):
        for x in range(16):
            r, g, b, a = image_array[y, x] / 255.0

            # Define quad vertices (2 triangles per quad) scaled down
            quad_vertices = [
                [x / 16, 0, -y / 16],
                [(x + 1) / 16, 0, -y / 16],
                [(x + 1) / 16, 0, -(y + 1) / 16],
                [x / 16, 0, -(y + 1) / 16],
            ]

            quad_colors = [[r, g, b, a]] * 4

            # Add vertices and colors
            vertices.extend(quad_vertices)
            colors.extend(quad_colors)

            # Add indices (2 triangles per quad)
            quad_indices = [
                index_offset, index_offset + 1, index_offset + 2,
                index_offset, index_offset + 2, index_offset + 3,
            ]
            indices.extend(quad_indices)

            index_offset += 4

    return np.array(vertices, dtype=np.float32), np.array(colors, dtype=np.float32), np.array(indices, dtype=np.uint32)

# Write the GLB file with multiple meshes
def save_to_glb(tiles, output_path):
    gltf = GLTF2()

    combined_buffer = b""
    buffer_views = []
    accessors = []
    meshes = []
    nodes = []

    for tile_index, image_array in enumerate(tiles):
        vertices, colors, indices = generate_mesh(image_array, tile_index)

        # Pack the vertex buffer
        vertex_buffer = b"".join([struct.pack("fff", *v) for v in vertices])
        color_buffer = b"".join([struct.pack("ffff", *c) for c in colors])
        index_buffer = b"".join([struct.pack("I", i) for i in indices])

        tile_buffer = vertex_buffer + color_buffer + index_buffer
        buffer_offset = len(combined_buffer)
        combined_buffer += tile_buffer

        # Create buffer views
        vertex_buffer_view = BufferView(buffer=0, byteOffset=buffer_offset, byteLength=len(vertex_buffer))
        color_buffer_view = BufferView(buffer=0, byteOffset=buffer_offset + len(vertex_buffer), byteLength=len(color_buffer))
        index_buffer_view = BufferView(buffer=0, byteOffset=buffer_offset + len(vertex_buffer) + len(color_buffer), byteLength=len(index_buffer))

        buffer_views.extend([vertex_buffer_view, color_buffer_view, index_buffer_view])

        # Create accessors
        vertex_accessor = Accessor(bufferView=len(buffer_views) - 3, byteOffset=0, componentType=5126, count=len(vertices), type="VEC3")
        color_accessor = Accessor(bufferView=len(buffer_views) - 2, byteOffset=0, componentType=5126, count=len(colors), type="VEC4")
        index_accessor = Accessor(bufferView=len(buffer_views) - 1, byteOffset=0, componentType=5125, count=len(indices), type="SCALAR")

        accessors.extend([vertex_accessor, color_accessor, index_accessor])

        # Create mesh
        mesh = Mesh()
        mesh.primitives = [{
            "attributes": {"POSITION": len(accessors) - 3, "COLOR_0": len(accessors) - 2},
            "indices": len(accessors) - 1
        }]
        meshes.append(mesh)

        # Create node for the mesh (stacked in one spot with row/column name)
        row = tile_index // 16
        column = tile_index % 16
        node = Node(mesh=len(meshes) - 1, name=f"row{row}_col{column}")
        nodes.append(node)

    gltf.buffers.append(Buffer(uri=None, byteLength=len(combined_buffer)))
    gltf.bufferViews.extend(buffer_views)
    gltf.accessors.extend(accessors)
    gltf.meshes.extend(meshes)
    gltf.nodes.extend(nodes)

    # Create a scene with all nodes
    scene = Scene(nodes=list(range(len(nodes))))
    gltf.scenes.append(scene)
    gltf.scene = 0

    # Add asset metadata
    gltf.asset = Asset(generator="ImageToModel", version="2.0")

    # Attach combined buffer to the GLTF object
    gltf.set_binary_blob(combined_buffer)

    # Save to file
    gltf.save(output_path)

# Main function
def main():
    input_image_path = "input.png"  # Replace with your image path
    output_glb_path = "output.glb"

    tiles = load_and_split_image(input_image_path)
    save_to_glb(tiles, output_glb_path)
    print(f"GLB model with multiple stacked meshes saved to {output_glb_path}")

if __name__ == "__main__":
    main()
