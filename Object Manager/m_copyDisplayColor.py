"""
Author: Mateo Vallejo
Website:
Version: 1.1.1
Description-US:Copy display color from first to multiple selected object.
"""

import c4d


def main():
    doc = c4d.documents.GetActiveDocument()

    # Retrieve selected objects in selection order, including explicitly selected children.
    selected_objs = doc.GetActiveObjects(
        c4d.GETACTIVEOBJECTFLAGS_CHILDREN | c4d.GETACTIVEOBJECTFLAGS_SELECTIONORDER)

    # Ensure at least two objects are selected (one source and one target).
    if len(selected_objs) < 2:
        return

    # Use the first selected object as the source for the color.
    source_color = selected_objs[0][c4d.ID_BASEOBJECT_COLOR]

    doc.StartUndo()
    try:
        # Loop through the rest of the selected objects and copy the color.
        for obj in selected_objs[1:]:
            doc.AddUndo(c4d.UNDOTYPE_CHANGE_NOCHILDREN, obj)

            # Display Color = Custom (True would mean 1 = Automatic).
            obj[c4d.ID_BASEOBJECT_USECOLOR] = c4d.ID_BASEOBJECT_USECOLOR_ALWAYS
            obj[c4d.ID_BASEOBJECT_COLOR] = source_color

            # MoGraph generators (Cloner, Matrix, Fracture...) store a color in this ID.
            # The Random effector uses the same ID for its "Indexed" checkbox, so only
            # write to it when it really holds a color.
            if isinstance(obj[c4d.ID_MG_TRANSFORM_COLOR], c4d.Vector):
                obj[c4d.ID_MG_TRANSFORM_COLOR] = source_color

            # Icon color follows the display color in the Object Manager.
            obj[c4d.ID_BASELIST_ICON_COLORIZE_MODE] = c4d.ID_BASELIST_ICON_COLORIZE_MODE_DISPLAYCOLOR
    finally:
        doc.EndUndo() # Always close the undo step, even if an error is raised
        c4d.EventAdd()


if __name__ == '__main__':
    main()