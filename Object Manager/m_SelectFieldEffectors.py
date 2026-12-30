"""
Author: Mateo Vallejo
Website: https://mateovallejo.com
Version: 1.0.0
Description-US: Select all effectors that use the selected field(s).
"""

import c4d

def iter_tree(node):
    """Yield node, its next siblings and all their descendants, top to bottom."""
    stack = [node]
    while stack:
        node = stack.pop()
        while node:
            yield node
            if node.GetDown():
                stack.append(node.GetNext())
                node = node.GetDown()
            else:
                node = node.GetNext()

def uses_any(doc, effector, targets):
    """Return True if a layer in the effector's Fields list links to a target."""
    field_list = effector[c4d.FIELDS]
    root = field_list.GetLayersRoot() if field_list else None
    if root is None:
        return False

    # Layers can be nested inside folders or used as masks, so check them all.
    for layer in iter_tree(root.GetFirst()):
        linked = layer.GetLinkedObject(doc)
        if linked is not None and linked in targets:
            return True
    return False

def main():
    doc = c4d.documents.GetActiveDocument()

    selected = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_CHILDREN)
    if not selected:
        c4d.gui.MessageDialog("Please select at least one field.")
        return

    effectors = [obj for obj in iter_tree(doc.GetFirstObject())
                 if obj.IsInstanceOf(c4d.Obaseeffector) and uses_any(doc, obj, selected)]
    if not effectors:
        c4d.gui.MessageDialog("No effectors are linked to the selected field.")
        return

    doc.StartUndo()
    for obj in selected + effectors:
        doc.AddUndo(c4d.UNDOTYPE_BITS, obj)

    # Replace the current selection with the effectors.
    doc.SetActiveObject(None, c4d.SELECTION_NEW)
    for obj in effectors:
        doc.SetActiveObject(obj, c4d.SELECTION_ADD)

    doc.EndUndo()
    c4d.EventAdd()

if __name__=='__main__':
    main()
