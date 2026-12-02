from math import hypot


class DisposalDetector:
    """
    Detects a disposal event using temporal person-object association.

    Required sequence:

        Frame N:
            person is associated with object

        Frame N+1:
            same object track is no longer associated with person

        => disposal event is immediately confirmed.

    Stationary tracking is retained as additional state information,
    but it does NOT delay incident creation.
    """

    def __init__(self):
        self.state = "NO_EVENT"
        self.last_event_conf = 0.0

        self.frame_number = 0

        # Object tracks that were recently associated with a person.
        self.held_objects = {}

        # Tracks that have already generated an incident.
        self.triggered = set()

        # Stationary tracking after release.
        self.stationary_counts = {}

        self.stationary_distance = 12.0
        self.stationary_required = 3

        self.last_event = None

    @staticmethod
    def _center(bbox):
        x1, y1, x2, y2 = bbox
        return (
            (float(x1) + float(x2)) / 2.0,
            (float(y1) + float(y2)) / 2.0,
        )

    @staticmethod
    def _distance(a, b):
        return hypot(a[0] - b[0], a[1] - b[1])

    def _object_near_person(self, person, waste):
        """
        Determine whether the object is currently associated with
        the person.

        We use an expanded person bounding box instead of a fixed
        ground zone.
        """

        px1, py1, px2, py2 = person["bbox"]
        ox, oy = self._center(waste["bbox"])

        width = float(px2 - px1)
        height = float(py2 - py1)

        # Expand the person box so an object held in the hand,
        # immediately beside the body, can still be associated.
        pad_x = width * 0.50
        pad_y = height * 0.20

        return (
            px1 - pad_x <= ox <= px2 + pad_x
            and
            py1 - pad_y <= oy <= py2 + pad_y
        )

    def _find_associated_person(self, waste, persons):
        """
        Find the person currently associated with this object.
        """

        if not persons:
            return None

        candidates = []

        for person in persons:
            if self._object_near_person(person, waste):
                pc = self._center(person["bbox"])
                wc = self._center(waste["bbox"])
                candidates.append(
                    (
                        self._distance(pc, wc),
                        person
                    )
                )

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]

    def _find_previous_object(self, waste):
        """
        Look up the previous object information for the same track.
        """

        track_id = waste.get("track_id")

        if track_id is None:
            return None

        return self.held_objects.get(track_id)

    def _calculate_event_confidence(self, person, waste):
        """
        Confidence combines the detector confidence of the person
        and object.

        The association itself is treated as a binary temporal
        condition.
        """

        person_conf = float(person.get("confidence", 0.0))
        waste_conf = float(waste.get("confidence", 0.0))

        confidence = (person_conf + waste_conf) / 2.0

        return max(0.0, min(0.99, confidence))

    def update(self, persons, wastes, frame_shape, frame=None):
        """
        Process one video frame.

        Returns:
            (event, snapshot_frame)

        event is None when there is no disposal event.

        When an object becomes separated from the person who was
        previously associated with it, an event is returned
        immediately and the current frame is returned as the
        snapshot frame.
        """

        self.frame_number += 1

        event = None
        snapshot_frame = None

        current_associations = {}

        # ---------------------------------------------------------
        # 1. Detect which objects are currently associated with
        #    which persons.
        # ---------------------------------------------------------

        for waste in wastes:
            track_id = waste.get("track_id")

            if track_id is None:
                continue

            person = self._find_associated_person(waste, persons)

            if person is not None:
                current_associations[track_id] = {
                    "person": person,
                    "waste": waste,
                }

        # ---------------------------------------------------------
        # 2. Check previously-held objects.
        #
        #    If the SAME track was associated with a person before
        #    but is no longer associated now, trigger immediately.
        # ---------------------------------------------------------

        for track_id, previous in list(self.held_objects.items()):

            if track_id in self.triggered:
                continue

            previous_person = previous["person"]
            previous_waste = previous["waste"]

            # The same tracked object is still associated.
            if track_id in current_associations:
                continue

            # Find the same object in the current frame.
            current_waste = None

            for waste in wastes:
                if waste.get("track_id") == track_id:
                    current_waste = waste
                    break

            # If ByteTrack temporarily lost the object, don't
            # immediately declare disposal.
            if current_waste is None:
                continue

            # -----------------------------------------------------
            # The critical condition:
            #
            # Previous frame:
            #     object associated with person
            #
            # Current frame:
            #     same object track exists
            #     but is no longer associated
            #
            # => IMMEDIATE DISPOSAL EVENT
            # -----------------------------------------------------

            self.state = "DISPOSAL_CONFIRMED"

            event_confidence = self._calculate_event_confidence(
                previous_person,
                current_waste
            )

            self.last_event_conf = event_confidence

            event = {
                "event_confidence": event_confidence,
                "person": {
                    "track_id": previous_person.get("track_id")
                },
                "waste": current_waste,
                "disposal_frame": self.frame_number,
                "release_frame": self.frame_number,
                "snapshot_frame": frame.copy() if frame is not None else None,
            }

            self.last_event = event
            self.triggered.add(track_id)

            snapshot_frame = event["snapshot_frame"]

            # Start stationary tracking after the release.
            self.stationary_counts[track_id] = 0

            break

        # ---------------------------------------------------------
        # 3. Update currently associated objects.
        #
        #    This establishes the "person had object" history.
        # ---------------------------------------------------------

        for track_id, association in current_associations.items():

            if track_id in self.triggered:
                continue

            self.held_objects[track_id] = {
                "person": association["person"],
                "waste": association["waste"],
                "frame": self.frame_number,
            }

            self.state = "PERSON_WITH_OBJECT"

            self.last_event_conf = self._calculate_event_confidence(
                association["person"],
                association["waste"]
            )

        # ---------------------------------------------------------
        # 4. Track released objects as stationary information.
        #    This does NOT create the incident.
        # ---------------------------------------------------------

        for waste in wastes:
            track_id = waste.get("track_id")

            if track_id is None:
                continue

            if track_id not in self.triggered:
                continue

            previous = self.held_objects.get(track_id)

            if previous is None:
                continue

            old_waste = previous["waste"]

            old_center = self._center(old_waste["bbox"])
            new_center = self._center(waste["bbox"])

            movement = self._distance(old_center, new_center)

            if movement <= self.stationary_distance:
                self.stationary_counts[track_id] = (
                    self.stationary_counts.get(track_id, 0) + 1
                )
            else:
                self.stationary_counts[track_id] = 0

        # ---------------------------------------------------------
        # 5. If an event was generated, return immediately.
        # ---------------------------------------------------------

        if event is not None:
            return event, snapshot_frame

        # ---------------------------------------------------------
        # 6. If there are triggered objects, display stationary
        #    state when appropriate.
        # ---------------------------------------------------------

        if any(
            count >= self.stationary_required
            for count in self.stationary_counts.values()
        ):
            self.state = "OBJECT_STATIONARY"

        elif self.triggered:
            self.state = "DISPOSAL_CONFIRMED"

        elif not current_associations:
            self.state = "NO_EVENT"

        return None, None