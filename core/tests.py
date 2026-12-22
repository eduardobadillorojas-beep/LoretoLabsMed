from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import RequestFactory, SimpleTestCase
from PIL import Image
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.filewriter import dcmwrite
from pydicom.uid import (
    ExplicitVRLittleEndian,
    MultiFrameGrayscaleByteSecondaryCaptureImageStorage,
    generate_uid,
)

from core import views


class ImagenInstanciaDicomTests(SimpleTestCase):
    def test_frame_1_devuelve_el_segundo_corte(self):
        dataset = Dataset()
        dataset.SOPClassUID = MultiFrameGrayscaleByteSecondaryCaptureImageStorage
        dataset.SOPInstanceUID = generate_uid()
        dataset.file_meta = FileMetaDataset()
        dataset.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        dataset.Rows = 2
        dataset.Columns = 2
        dataset.NumberOfFrames = 2
        dataset.SamplesPerPixel = 1
        dataset.PhotometricInterpretation = "MONOCHROME2"
        dataset.BitsAllocated = 8
        dataset.BitsStored = 8
        dataset.HighBit = 7
        dataset.PixelRepresentation = 0
        dataset.PixelData = bytes([
            0, 0, 0, 0,        # Primer corte.
            255, 0, 0, 255,    # Segundo corte.
        ])

        dicom = BytesIO()
        dcmwrite(dicom, dataset, enforce_file_format=True)
        dicom.seek(0)

        archivo = Mock()
        archivo.open.return_value = dicom
        instancia = SimpleNamespace(
            id=1,
            archivo_estudio=SimpleNamespace(archivo=archivo),
        )
        membresia = SimpleNamespace(rol="TECNICO", institucion=object())
        request = RequestFactory().get("/", {"frame": 1, "wc": 128, "ww": 256})
        request.user = SimpleNamespace(is_authenticated=True)

        with (
            patch.object(views, "obtener_membresia_usuario", return_value=membresia),
            patch.object(views, "get_object_or_404", return_value=instancia),
            patch.object(views, "pixel_array", wraps=views.pixel_array) as decodificar,
        ):
            respuesta = views.imagen_instancia_dicom(request, estudio_id=1, instancia_id=1)

        self.assertEqual(respuesta.status_code, 200, respuesta.content[:300])
        self.assertEqual(respuesta["Content-Type"], "image/png")
        decodificar.assert_called_once_with(dicom, index=1)

        with Image.open(BytesIO(respuesta.content)) as imagen:
            self.assertEqual(imagen.size, (2, 2))
            self.assertEqual(list(imagen.getdata()), [254, 0, 0, 254])