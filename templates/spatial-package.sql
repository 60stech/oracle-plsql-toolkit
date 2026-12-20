-- Oracle Spatial helper package template (11g+; GeoJSON functions 12c+)
-- Package helper Oracle Spatial: guardie SRID, validazione, ricerche indicizzate.
CREATE OR REPLACE PACKAGE geo_api AS
  /**
   * Spatial helpers with SRID discipline. Storage SRID: 4326 (WGS84 lon/lat).
   * Transaction: caller commits.
   * @since 1.0.0 (Oracle 11g+)
   */
  c_storage_srid CONSTANT NUMBER := 4326;
  e_wrong_srid   EXCEPTION;  -- -20101
  e_invalid_geom EXCEPTION;  -- -20102

  /** Raise -20101 unless geometry SRID = storage SRID. */
  PROCEDURE assert_srid(p_geom IN SDO_GEOMETRY);

  /** Raise -20102 with validation context unless geometry is valid. */
  PROCEDURE assert_valid(p_geom IN SDO_GEOMETRY, p_tolerance IN NUMBER DEFAULT 0.0000005);

  /** Point constructor, lon/lat order explicit. */
  FUNCTION make_point(p_lon IN NUMBER, p_lat IN NUMBER) RETURN SDO_GEOMETRY;
END geo_api;
/

CREATE OR REPLACE PACKAGE BODY geo_api AS
  PROCEDURE assert_srid(p_geom IN SDO_GEOMETRY) IS
  BEGIN
    IF p_geom IS NULL OR p_geom.sdo_srid IS NULL OR p_geom.sdo_srid <> c_storage_srid THEN
      RAISE_APPLICATION_ERROR(-20101,
        'Expected SRID ' || c_storage_srid || ', got ' || NVL(TO_CHAR(p_geom.sdo_srid),'NULL'));
    END IF;
  END;

  PROCEDURE assert_valid(p_geom IN SDO_GEOMETRY, p_tolerance IN NUMBER DEFAULT 0.0000005) IS
    l_result VARCHAR2(4000);
  BEGIN
    l_result := SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT(p_geom, p_tolerance);
    IF l_result <> 'TRUE' THEN
      RAISE_APPLICATION_ERROR(-20102, 'Invalid geometry: ' || l_result);
    END IF;
  END;

  FUNCTION make_point(p_lon IN NUMBER, p_lat IN NUMBER) RETURN SDO_GEOMETRY IS
  BEGIN
    IF p_lon NOT BETWEEN -180 AND 180 OR p_lat NOT BETWEEN -90 AND 90 THEN
      RAISE_APPLICATION_ERROR(-20103, 'Lon/lat out of range (swapped coordinates?)');
    END IF;
    RETURN SDO_GEOMETRY(2001, c_storage_srid,
             SDO_POINT_TYPE(p_lon, p_lat, NULL), NULL, NULL);
  END;
END geo_api;
/

-- Metadata + index (run once; tolerance in degrees for 4326)
-- INSERT INTO user_sdo_geom_metadata VALUES ('ASSETS','GEOM',
--   SDO_DIM_ARRAY(SDO_DIM_ELEMENT('X',-180,180,0.0000005),
--                 SDO_DIM_ELEMENT('Y',-90,90,0.0000005)), 4326);
-- COMMIT;
-- CREATE INDEX assets_geom_sidx ON assets(geom)
--   INDEXTYPE IS MDSYS.SPATIAL_INDEX_V2;  -- 11g: MDSYS.SPATIAL_INDEX
