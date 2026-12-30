"""
Author: Mateo Vallejo
Website:
Version: 1.0.0
Name-US: m_SwapObject
Description-US: Swap two objects and relink everything that pointed to the first one. Select the OLD object, then the NEW one. CTRL: also delete the old object. SHIFT: only swap the links, don't move anything.

Usage:
    1. Select the object to replace (OLD).
    2. Ctrl-select the replacement (NEW).
    3. Run the script.

    Click          NEW takes OLD's place in the hierarchy and its transform,
                   OLD goes where NEW was. Links to OLD now point to NEW.
    CTRL + Click   Same, but OLD is deleted.
    SHIFT + Click  Only the links are changed.

Notes:
    - Links are changed in objects, tags, user data, Xpresso, fields,
      include/exclude lists, materials, render settings...
    - Links stored inside OLD or NEW (or their children / tags) are left as
      they are. Otherwise an Instance of OLD would end up pointing to itself.
    - Joints in weight tags are not relinked, they are listed in the console.
    - Each object keeps its own children, tags and animation.
"""

import c4d
from c4d import gui


def IterBranch(node):
    """Yields node and everything below it: children, tags, shaders, tracks, Xpresso nodes..."""
    stack = [node]
    while stack:
        current = stack.pop()
        yield current

        child = current.GetDown()
        while child:
            stack.append(child)
            child = child.GetNext()

        for info in current.GetBranchInfo(c4d.GETBRANCHINFO_NONE) or []:
            child = info["head"].GetFirst()
            while child:
                stack.append(child)
                child = child.GetNext()


def IterScene(doc):
    """Yields all the objects, materials, render settings and takes with their branches."""
    roots = [doc.GetFirstObject(), doc.GetFirstMaterial(), doc.GetFirstRenderData()]
    takeData = doc.GetTakeData()
    if takeData:
        roots.append(takeData.GetMainTake())
    for root in roots:
        while root:
            for node in IterBranch(root):
                yield node
            root = root.GetNext()


def IterFieldLayers(layer):
    while layer:
        yield layer
        for sub in IterFieldLayers(layer.GetDown()):
            yield sub
        masks = layer.GetMaskHead()
        if masks:
            for sub in IterFieldLayers(masks.GetFirst()):
                yield sub
        layer = layer.GetNext()


def FindLinks(doc, node, target):
    """Returns the parameter ids of node that link to target."""
    found = []

    # The Xpresso object node keeps its reference outside of the normal container
    if isinstance(node, c4d.modules.graphview.GvNode):
        try:
            if node[c4d.GV_OBJECT_OBJECT_ID] == target:
                found.append(c4d.GV_OBJECT_OBJECT_ID)
        except Exception:
            pass
        return found

    data = node.GetDataInstance()
    if data is None:
        return found

    def scan(bc, prefix):
        for i in range(len(bc)):
            cid = bc.GetIndexId(i)
            if cid == c4d.NOTOK:
                break
            kind = bc.GetType(cid)
            pid = prefix + (cid,)

            if kind == c4d.DTYPE_BASELISTLINK:
                if bc.GetLink(cid, doc) == target:
                    found.append(pid)

            elif kind == c4d.CUSTOMDATATYPE_INEXCLUDE_LIST:
                items = bc.GetCustomDataType(cid)
                if items and any(items.ObjectFromIndex(doc, n) == target
                                 for n in range(items.GetObjectCount())):
                    found.append(pid)

            elif kind == c4d.CUSTOMDATATYPE_FIELDLIST:
                fields = bc.GetCustomDataType(cid)
                if fields:
                    root = fields.GetLayersRoot()
                    if any(layer.GetLinkedObject(doc) == target
                           for layer in IterFieldLayers(root.GetDown())):
                        found.append(pid)

            elif cid == c4d.ID_USERDATA and not prefix:
                scan(bc.GetContainerInstance(cid), pid)

    scan(data, ())
    return found


def SetLink(doc, node, pid, source, target):
    """Points one parameter of node from source to target."""
    value = node[pid]

    if isinstance(value, c4d.InExcludeData):
        result = c4d.InExcludeData()
        for i in range(value.GetObjectCount()):
            obj = value.ObjectFromIndex(doc, i)
            if obj is not None:
                result.InsertObject(target if obj == source else obj, value.GetFlags(i))
        node[pid] = result

    elif isinstance(value, c4d.FieldList):
        root = value.GetLayersRoot()
        for layer in IterFieldLayers(root.GetDown()):
            if layer.GetLinkedObject(doc) == source:
                layer.SetLinkedObject(target)
        # Without clearing the list first C4D loses the new link
        node[pid] = c4d.FieldList()
        node[pid] = value

    else:
        node[pid] = target


def IsAncestor(ancestor, obj):
    while obj:
        if obj == ancestor:
            return True
        obj = obj.GetUp()
    return False


def AddLinkUndo(doc, node):
    if isinstance(node, c4d.modules.graphview.GvNode):
        # Xpresso nodes are stored in the undo of their tag
        node = node.GetNodeMaster().GetOwner()
    if isinstance(node, c4d.BaseObject):
        doc.AddUndo(c4d.UNDOTYPE_CHANGE_SMALL, node)
    elif node is not None:
        doc.AddUndo(c4d.UNDOTYPE_CHANGE, node)


def HasJoint(doc, node, target):
    return isinstance(node, c4d.modules.character.CAWeightTag) and any(
        node.GetJoint(i, doc) == target for i in range(node.GetJointCount()))


def SwapLinks(doc, old, new):
    """Redirects every link from old to new. Returns the names of the relinked and skipped elements."""
    # Links that live inside the swapped objects are left alone
    inside = set(hash(node) for obj in (old, new) for node in IterBranch(obj))
    nodes = [node for node in IterScene(doc) if hash(node) not in inside]

    changed, skipped = [], []
    for node in nodes:
        name = node.GetName() or node.GetTypeName()
        if HasJoint(doc, node, old):
            skipped.append(name)

        links = FindLinks(doc, node, old)
        if not links:
            continue
        AddLinkUndo(doc, node)
        for pid in links:
            SetLink(doc, node, pid, old, new)
        # Only check the edited parameters: constraints also remember their previous target
        relinked, remaining = FindLinks(doc, node, new), FindLinks(doc, node, old)
        if all(pid in relinked and pid not in remaining for pid in links):
            changed.append(name)
        else:
            skipped.append(name)

    return changed, skipped


def SwapPlaces(doc, old, new):
    """Exchanges hierarchy position and global transform of two objects."""
    oldMg, newMg = old.GetMg(), new.GetMg()

    doc.AddUndo(c4d.UNDOTYPE_CHANGE, old)
    doc.AddUndo(c4d.UNDOTYPE_CHANGE, new)

    # Placeholders keep both positions valid, even if the objects are neighbors
    oldMark, newMark = c4d.BaseObject(c4d.Onull), c4d.BaseObject(c4d.Onull)
    oldMark.InsertAfter(old)
    newMark.InsertAfter(new)
    old.Remove()
    new.Remove()
    new.InsertAfter(oldMark)
    old.InsertAfter(newMark)
    oldMark.Remove()
    newMark.Remove()

    new.SetMg(oldMg)
    old.SetMg(newMg)


def Swap(doc, old, new, linksOnly=False, deleteOld=False):
    doc.StartUndo()
    try:
        result = SwapLinks(doc, old, new)
        if not linksOnly:
            SwapPlaces(doc, old, new)
            if deleteOld:
                doc.AddUndo(c4d.UNDOTYPE_DELETEOBJ, old)
                old.Remove()
    finally:
        doc.EndUndo()
    return result


def main():
    doc = c4d.documents.GetActiveDocument()
    selected = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_SELECTIONORDER)
    if len(selected) != 2:
        gui.MessageDialog("Select two objects: first the OLD one, then the NEW one.")
        return
    old, new = selected

    state = c4d.BaseContainer()
    gui.GetInputState(c4d.BFM_INPUT_KEYBOARD, c4d.BFM_INPUT_CHANNEL, state)
    qualifier = state[c4d.BFM_INPUT_QUALIFIER] or 0
    linksOnly = bool(qualifier & c4d.QSHIFT)
    deleteOld = bool(qualifier & c4d.QCTRL) and not linksOnly

    if not linksOnly and (IsAncestor(old, new) or IsAncestor(new, old)):
        gui.MessageDialog("One object is inside the other, so they can't trade places.\n"
                          "Use SHIFT to swap only the links.")
        return

    changed, skipped = Swap(doc, old, new, linksOnly, deleteOld)
    c4d.EventAdd()

    print("m_SwapObject: '%s' -> '%s', relinked %d element(s)" % (old.GetName(), new.GetName(), len(changed)))
    for name in changed:
        print("   - " + name)
    if skipped:
        print("   Not relinked, check by hand: " + ", ".join(skipped))


if __name__ == '__main__':
    main()
