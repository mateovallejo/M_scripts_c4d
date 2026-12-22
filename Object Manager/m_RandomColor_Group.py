"""
Author: Mateo Vallejo
Website:
Version: 1.0.1
Description-US:Set same random display color to current object or tag selection.
"""

import c4d
import random


def RandomValueC():
    return min(random.random(), .7) # Limited


def main():
    doc = c4d.documents.GetActiveDocument() # Get active Cinema 4D document
    selection = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_CHILDREN) # Get object selection
    tags = doc.GetActiveTags() # Get selected tags

    if not selection and not tags:
        return # If nothing is selected, exit

    # Generate a single random color
    color = c4d.Vector(RandomValueC(), RandomValueC(), RandomValueC())

    doc.StartUndo() # Start recording undos
    try:
        # Apply the random color to selected objects
        for obj in selection:
            doc.AddUndo(c4d.UNDOTYPE_CHANGE_NOCHILDREN, obj) # Record undo
            obj[c4d.ID_BASEOBJECT_USECOLOR] = c4d.ID_BASEOBJECT_USECOLOR_ALWAYS # Display Color = Custom
            obj[c4d.ID_BASEOBJECT_COLOR] = color

            # MoGraph generators (Cloner, Matrix, Fracture...) store a color in this ID.
            # The Random effector uses the same ID for its "Indexed" checkbox, so only
            # write to it when it really holds a color.
            if isinstance(obj[c4d.ID_MG_TRANSFORM_COLOR], c4d.Vector):
                obj[c4d.ID_MG_TRANSFORM_COLOR] = color

            obj[c4d.ID_BASELIST_ICON_COLOR] = color
            obj[c4d.ID_BASELIST_ICON_COLORIZE_MODE] = c4d.ID_BASELIST_ICON_COLORIZE_MODE_DISPLAYCOLOR

        # Apply the random color to selected tags
        for tag in tags:
            doc.AddUndo(c4d.UNDOTYPE_CHANGE_NOCHILDREN, tag) # Record undo
            tag[c4d.ID_BASELIST_ICON_COLORIZE_MODE] = c4d.ID_BASELIST_ICON_COLORIZE_MODE_CUSTOM
            tag[c4d.ID_BASELIST_ICON_COLOR] = color
    finally:
        doc.EndUndo() # Always close the undo step, even if an error is raised
        c4d.EventAdd() # Refresh Cinema 4D


# Execute main()
if __name__ == '__main__':
    main()