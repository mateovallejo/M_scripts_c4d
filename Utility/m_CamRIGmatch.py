import c4d

def main():
    doc = c4d.documents.GetActiveDocument()
    selection = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_SELECTIONORDER)

    if len(selection) < 2:
        print("Select source camera first, destination object second.")
        return

    source = selection[0]
    target = selection[1]

    doc.StartUndo()

    try:
        # --------------------------------------------------
        # 1. Copy rotation and camera parameters to User Data
        # --------------------------------------------------

        mappings = [
            (c4d.ID_BASEOBJECT_REL_ROTATION, c4d.VECTOR_X, 1, c4d.DTYPE_REAL),
            (c4d.ID_BASEOBJECT_REL_ROTATION, c4d.VECTOR_Y, 2, c4d.DTYPE_REAL),
            (c4d.ID_BASEOBJECT_REL_ROTATION, c4d.VECTOR_Z, 3, c4d.DTYPE_REAL),
            (c4d.RSCAMERAOBJECT_BOKEH_ENABLED, None, 11, c4d.DTYPE_BOOL),
            (c4d.RSCAMERAOBJECT_FNUMBER_VALUE, None, 12, c4d.DTYPE_REAL),
            (c4d.RSCAMERAOBJECT_FOCAL_LENGTH, None, 8, c4d.DTYPE_REAL),
        ]

        doc.AddUndo(c4d.UNDOTYPE_CHANGE, target)

        for parameter, component, userdata_id, target_type in mappings:

            if component is not None:
                source_id = c4d.DescID(
                    c4d.DescLevel(parameter, c4d.DTYPE_VECTOR, 0),
                    c4d.DescLevel(component, c4d.DTYPE_REAL, 0)
                )
            else:
                source_id = c4d.DescID(
                    c4d.DescLevel(parameter, target_type, 0)
                )

            target_id = c4d.DescID(
                c4d.DescLevel(c4d.ID_USERDATA, c4d.DTYPE_SUBCONTAINER, 0),
                c4d.DescLevel(userdata_id, target_type, 1)
            )

            value = source.GetParameter(source_id, c4d.DESCFLAGS_GET_0)

            if value is not None:
                target.SetParameter(
                    target_id, value, c4d.DESCFLAGS_SET_0
                )

        # --------------------------------------------------
        # 2. Get focus distance
        # --------------------------------------------------

        focus_distance = source[c4d.RSCAMERAOBJECT_FOCUS_DISTANCE]

        # --------------------------------------------------
        # 3. Create Focus Distance Null
        # --------------------------------------------------

        null = c4d.BaseObject(c4d.Onull)
        null.SetName("Focus Distance")
        null.SetRelPos(c4d.Vector(0, 0, focus_distance))

        doc.AddUndo(c4d.UNDOTYPE_NEW, null)
        null.InsertUnder(source)

        # --------------------------------------------------
        # 4. Copy Null global position to target
        # --------------------------------------------------

        global_position = null.GetMg().off

        target[c4d.ID_BASEOBJECT_REL_POSITION] = global_position

        # --------------------------------------------------
        # 5. Copy negative focus distance to User Data ID 7
        # --------------------------------------------------

        target_id = c4d.DescID(
            c4d.DescLevel(c4d.ID_USERDATA, c4d.DTYPE_SUBCONTAINER, 0),
            c4d.DescLevel(7, c4d.DTYPE_REAL, 1)
        )

        target.SetParameter(
            target_id,
            -focus_distance,
            c4d.DESCFLAGS_SET_0
        )

    finally:
        doc.EndUndo()

    c4d.EventAdd()

    print("Camera parameters copied successfully.")
    print("Focus position:", global_position)
    print("Negative focus distance:", -focus_distance)


if __name__ == "__main__":
    main()