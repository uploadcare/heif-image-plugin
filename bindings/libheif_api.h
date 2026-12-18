/* Versioned structures allocated by libheif describe only the prefix we
   access. Keep every intervening field. Never allocate or copy these by value. */
typedef uint32_t heif_item_id;
typedef uint32_t heif_property_id;
struct heif_context;
struct heif_image_handle;
struct heif_image;
struct heif_reading_options;
struct heif_init_params;

enum heif_error_code { heif_error_Encoding_error = 9 };
enum heif_suberror_code { heif_suberror_Cannot_write_output_data = 5000 };
struct heif_error {
    enum heif_error_code code;
    enum heif_suberror_code subcode;
    const char* message;
};

enum heif_filetype_result { heif_filetype_no = 0 };
enum heif_colorspace {
    heif_colorspace_RGB = 1,
    heif_colorspace_monochrome = 2,
    heif_colorspace_YCbCr = 0
};
enum heif_chroma {
    heif_chroma_interleaved_RGB = 10,
    heif_chroma_interleaved_RGBA = 11,
    heif_chroma_monochrome = 0,
    heif_chroma_420 = 1,
    heif_chroma_422 = 2,
    heif_chroma_444 = 3,
    heif_chroma_undefined = 99
};
enum heif_channel {
    heif_channel_interleaved = 10,
    heif_channel_Y = 0,
    heif_channel_Alpha = 6
};
enum heif_color_profile_type {
    heif_color_profile_type_rICC = 0x72494343,
    heif_color_profile_type_prof = 0x70726f66
};
enum heif_item_property_type {
    heif_item_property_type_transform_mirror = 0x696d6972,
    heif_item_property_type_transform_rotation = 0x69726f74,
    heif_item_property_type_transform_crop = 0x636c6170
};
enum heif_transform_mirror_direction { heif_transform_mirror_direction_horizontal = 1 };

enum heif_chroma_downsampling_algorithm {
    heif_chroma_downsampling_nearest_neighbor = 1,
    heif_chroma_downsampling_average = 2,
    heif_chroma_downsampling_sharp_yuv = 3
};
enum heif_chroma_upsampling_algorithm {
    heif_chroma_upsampling_nearest_neighbor = 1,
    heif_chroma_upsampling_bilinear = 2
};
struct heif_color_conversion_options {
    uint8_t version;
    enum heif_chroma_downsampling_algorithm preferred_chroma_downsampling_algorithm;
    enum heif_chroma_upsampling_algorithm preferred_chroma_upsampling_algorithm;
    uint8_t only_use_preferred_chroma_algorithm;
};

enum heif_progress_step { heif_progress_step_total = 0 };

struct heif_decoding_options {
    uint8_t version;
    uint8_t ignore_transformations;
    void (*start_progress)(enum heif_progress_step, int, void*);
    void (*on_progress)(enum heif_progress_step, int, void*);
    void (*end_progress)(enum heif_progress_step, void*);
    void* progress_user_data;
    uint8_t convert_hdr_to_8bit;
    uint8_t strict_decoding;
    const char* decoder_id;
    struct heif_color_conversion_options color_conversion_options;
};

uint32_t heif_get_version_number(void);
struct heif_error heif_init(struct heif_init_params*);
void heif_deinit(void);
enum heif_filetype_result heif_check_filetype(const uint8_t*, int);
struct heif_context* heif_context_alloc(void);
void heif_context_free(struct heif_context*);
void heif_context_set_max_decoding_threads(struct heif_context*, int);
void heif_context_set_maximum_image_size_limit(struct heif_context*, int);
struct heif_error heif_context_read_from_memory_without_copy(
    struct heif_context*, const void*, size_t, const struct heif_reading_options*);
struct heif_error heif_context_get_primary_image_handle(
    struct heif_context*, struct heif_image_handle**);
void heif_image_handle_release(const struct heif_image_handle*);
int heif_image_handle_get_width(const struct heif_image_handle*);
int heif_image_handle_get_height(const struct heif_image_handle*);
int heif_image_handle_get_ispe_width(const struct heif_image_handle*);
int heif_image_handle_get_ispe_height(const struct heif_image_handle*);
int heif_image_handle_has_alpha_channel(const struct heif_image_handle*);
int heif_image_handle_get_luma_bits_per_pixel(const struct heif_image_handle*);
struct heif_error heif_image_handle_get_preferred_decoding_colorspace(
    const struct heif_image_handle*, enum heif_colorspace*, enum heif_chroma*);
heif_item_id heif_image_handle_get_item_id(const struct heif_image_handle*);
int heif_item_get_transformation_properties(
    const struct heif_context*, heif_item_id, heif_property_id*, int);
enum heif_item_property_type heif_item_get_property_type(
    const struct heif_context*, heif_item_id, heif_property_id);
enum heif_transform_mirror_direction heif_item_get_property_transform_mirror(
    const struct heif_context*, heif_item_id, heif_property_id);
int heif_item_get_property_transform_rotation_ccw(
    const struct heif_context*, heif_item_id, heif_property_id);
void heif_item_get_property_transform_crop_borders(
    const struct heif_context*, heif_item_id, heif_property_id,
    int, int, int*, int*, int*, int*);
int heif_image_handle_get_number_of_metadata_blocks(
    const struct heif_image_handle*, const char*);
int heif_image_handle_get_list_of_metadata_block_IDs(
    const struct heif_image_handle*, const char*, heif_item_id*, int);
const char* heif_image_handle_get_metadata_type(
    const struct heif_image_handle*, heif_item_id);
const char* heif_image_handle_get_metadata_content_type(
    const struct heif_image_handle*, heif_item_id);
size_t heif_image_handle_get_metadata_size(const struct heif_image_handle*, heif_item_id);
struct heif_error heif_image_handle_get_metadata(
    const struct heif_image_handle*, heif_item_id, void*);
enum heif_color_profile_type heif_image_handle_get_color_profile_type(
    const struct heif_image_handle*);
size_t heif_image_handle_get_raw_color_profile_size(const struct heif_image_handle*);
struct heif_error heif_image_handle_get_raw_color_profile(
    const struct heif_image_handle*, void*);
struct heif_decoding_options* heif_decoding_options_alloc(void);
void heif_decoding_options_free(struct heif_decoding_options*);
struct heif_error heif_decode_image(
    const struct heif_image_handle*, struct heif_image**,
    enum heif_colorspace, enum heif_chroma, const struct heif_decoding_options*);
const uint8_t* heif_image_get_plane_readonly(const struct heif_image*, enum heif_channel, int*);
void heif_image_release(const struct heif_image*);

/* Encoding APIs available in libheif 1.17. */
struct heif_encoder;
struct heif_encoder_descriptor;
enum heif_compression_format {
    heif_compression_HEVC = 1,
    heif_compression_AV1 = 4
};
enum heif_orientation { heif_orientation_normal = 1 };
enum heif_color_primaries { heif_color_primaries_unspecified = 2 };
enum heif_transfer_characteristics { heif_transfer_characteristic_unspecified = 2 };
enum heif_matrix_coefficients { heif_matrix_coefficients_unspecified = 2 };
struct heif_color_profile_nclx {
    uint8_t version;
    enum heif_color_primaries color_primaries;
    enum heif_transfer_characteristics transfer_characteristics;
    enum heif_matrix_coefficients matrix_coefficients;
    uint8_t full_range_flag;
};
struct heif_encoding_options {
    uint8_t version;
    uint8_t save_alpha_channel;
    uint8_t macOS_compatibility_workaround;
    uint8_t save_two_colr_boxes_when_ICC_and_nclx_available;
    struct heif_color_profile_nclx* output_nclx_profile;
    uint8_t macOS_compatibility_workaround_no_nclx_profile;
    enum heif_orientation image_orientation;
    struct heif_color_conversion_options color_conversion_options;
};
struct heif_writer {
    int writer_api_version;
    struct heif_error (*write)(struct heif_context*, const void*, size_t, void*);
};
int heif_get_encoder_descriptors(enum heif_compression_format, const char*,
                                const struct heif_encoder_descriptor**, int);
const char* heif_encoder_descriptor_get_id_name(const struct heif_encoder_descriptor*);
struct heif_error heif_context_get_encoder(
    struct heif_context*, const struct heif_encoder_descriptor*, struct heif_encoder**);
void heif_encoder_release(struct heif_encoder*);
struct heif_error heif_encoder_set_lossy_quality(struct heif_encoder*, int);
struct heif_error heif_encoder_parameter_integer_valid_values(
    struct heif_encoder*, const char*, int*, int*, int*, int*, int*, const int**);
struct heif_error heif_encoder_set_parameter(struct heif_encoder*, const char*, const char*);
struct heif_error heif_image_create(
    int, int, enum heif_colorspace, enum heif_chroma, struct heif_image**);
struct heif_error heif_image_add_plane(struct heif_image*, enum heif_channel, int, int, int);
uint8_t* heif_image_get_plane(struct heif_image*, enum heif_channel, int*);
struct heif_error heif_image_set_raw_color_profile(
    struct heif_image*, const char*, const void*, size_t);
struct heif_color_profile_nclx* heif_nclx_color_profile_alloc(void);
void heif_nclx_color_profile_free(struct heif_color_profile_nclx*);
struct heif_error heif_nclx_color_profile_set_color_primaries(
    struct heif_color_profile_nclx*, uint16_t);
struct heif_error heif_nclx_color_profile_set_transfer_characteristics(
    struct heif_color_profile_nclx*, uint16_t);
struct heif_error heif_nclx_color_profile_set_matrix_coefficients(
    struct heif_color_profile_nclx*, uint16_t);
struct heif_encoding_options* heif_encoding_options_alloc(void);
void heif_encoding_options_free(struct heif_encoding_options*);
struct heif_error heif_context_encode_image(
    struct heif_context*, const struct heif_image*, struct heif_encoder*,
    const struct heif_encoding_options*, struct heif_image_handle**);
struct heif_error heif_context_add_exif_metadata(
    struct heif_context*, const struct heif_image_handle*, const void*, int);
struct heif_error heif_context_write(struct heif_context*, struct heif_writer*, void*);
struct heif_error heif_context_add_XMP_metadata(
    struct heif_context*, const struct heif_image_handle*, const void*, int);

/* Optional since libheif 1.19. */
struct heif_security_limits {
    uint8_t version;

    /* Version 1 (libheif 1.19). */
    uint64_t max_image_size_pixels;
    uint64_t max_number_of_tiles;
    uint32_t max_bayer_pattern_pixels;
    uint32_t max_items;
    uint32_t max_color_profile_size;
    uint64_t max_memory_block_size;
    uint32_t max_components;
    uint32_t max_iloc_extents_per_item;
    uint32_t max_size_entity_group;
    uint32_t max_children_per_box;

    /* Version 2 (libheif 1.20). */
    uint64_t max_total_memory;
};

struct heif_security_limits* heif_context_get_security_limits(
    const struct heif_context*);
