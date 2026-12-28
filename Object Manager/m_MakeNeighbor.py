"""
Author: Mateo Vallejo
Website:
Version: 1.0.0
Description-US: Place selected objects next to the last selected object in the hierarchy.
"""

import c4d

def is_ancestor(obj, target):
    """Return True if obj is a parent, at any level, of target."""
    parent = target.GetUp()
    while parent:
        if parent == obj:
            return True
        parent = parent.GetUp()
    return False

def main():
    doc = c4d.documents.GetActiveDocument()

    # Retrieve selected objects in selection order if available
    if hasattr(c4d, 'GETACTIVEOBJECTFLAGS_SELECTIONORDER'):
        selected_objs = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_SELECTIONORDER)
    else:
        selected_objs = doc.GetActiveObjects(0)

    if not selected_objs or len(selected_objs) < 2:
        return

    # The last selected object is the target.
    target_obj = selected_objs[-1]

    # An object can't become a sibling of something inside its own hierarchy.
    objs_to_move = [obj for obj in selected_objs[:-1] if not is_ancestor(obj, target_obj)]
    if not objs_to_move:
        return

    doc.StartUndo()

    # Insert each object after the previous one to keep the selection order.
    previous_obj = target_obj
    for obj in objs_to_move:
        mg = obj.GetMg()
        doc.AddUndo(c4d.UNDOTYPE_CHANGE, obj)
        obj.Remove()
        obj.InsertAfter(previous_obj)
        obj.SetMg(mg)
        previous_obj = obj

    doc.EndUndo()
    c4d.EventAdd()

if __name__=='__main__':
    main()
