"""
Author: Mateo Vallejo
Website: https://mateovallejo.com
Version: 1.0.0
Description-US: Reverse the order of the selected objects in the Object Manager.
"""

import c4d

def get_selected_groups(doc):
    """Return lists of selected siblings, each in top to bottom order."""
    groups = []
    stack = [doc.GetFirstObject()]
    while stack:
        obj = stack.pop()
        group = []
        while obj:
            if obj.GetBit(c4d.BIT_ACTIVE):
                group.append(obj)
            if obj.GetDown():
                stack.append(obj.GetDown())
            obj = obj.GetNext()
        if len(group) > 1:
            groups.append(group)
    return groups

def swap_siblings(doc, upper, lower):
    """Swap two objects under the same parent. upper must be above lower."""
    lower_pred = lower.GetPred()

    doc.AddUndo(c4d.UNDOTYPE_CHANGE, lower)
    lower.Remove()
    lower.InsertBefore(upper)

    # If they were adjacent, the first move already swapped them.
    if lower_pred != upper:
        doc.AddUndo(c4d.UNDOTYPE_CHANGE, upper)
        upper.Remove()
        upper.InsertAfter(lower_pred)

def main():
    doc = c4d.documents.GetActiveDocument()

    # Objects are only reversed among siblings, so parenting never changes.
    groups = get_selected_groups(doc)
    if not groups:
        return

    doc.StartUndo()

    # Swap first with last, second with second to last, and so on.
    # Unselected objects in between keep their place.
    for group in groups:
        for i in range(len(group) // 2):
            swap_siblings(doc, group[i], group[-1 - i])

    doc.EndUndo()
    c4d.EventAdd()

if __name__=='__main__':
    main()
